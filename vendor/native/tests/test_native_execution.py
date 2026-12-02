"""Optional independent execution of generated RV32 machine code.

Needs GNU RISC-V binutils, a C preprocessor, unicorn and pyelftools. This
checks generated instruction results and ABI restoration on an emulator;
it does not certify ESP-IDF integration or physical ESP32-C6 behavior.
Override tool paths with RISCV_AS, RISCV_LD and CPP environment variables.
"""
from pathlib import Path
import os
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest

from firmware_idf import generate_project
from source_vectors import SOURCE_OPERATIONS, load_source_vectors


ROOT = Path(__file__).resolve().parents[1]


def tool(variable, candidates):
    if os.environ.get(variable):
        return shutil.which(os.environ[variable])
    return next((found for name in candidates if (found := shutil.which(name))), None)


class NativeExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from elftools.elf.elffile import ELFFile
            from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32
            from unicorn import riscv_const
        except ImportError as error:
            raise unittest.SkipTest("Optional native check needs unicorn and pyelftools") from error
        assembler = tool("RISCV_AS", ("riscv32-esp-elf-as", "riscv64-unknown-elf-as"))
        linker = tool("RISCV_LD", ("riscv32-esp-elf-ld", "riscv64-unknown-elf-ld"))
        preprocessor = tool("CPP", ("gcc", "cc", "clang", "riscv32-esp-elf-gcc"))
        if not all((assembler, linker, preprocessor)):
            raise unittest.SkipTest("Optional native check needs RISC-V binutils and a C preprocessor")
        cls.sources = [load_source_vectors(ROOT / "sources/act4", op) for op in SOURCE_OPERATIONS]
        cls.Uc, cls.arch, cls.mode, cls.registers = Uc, UC_ARCH_RISCV, UC_MODE_RISCV32, riscv_const
        with TemporaryDirectory() as temporary:
            work = Path(temporary)
            generate_project(work / "project", cls.sources, "1" * 32)
            commands = [
                [preprocessor, "-E", "-P", "-x", "assembler-with-cpp",
                 str(work / "project/main/replay.S"), "-o", str(work / "replay.s")],
                [assembler, "-march=rv32imac_zicsr", "-mabi=ilp32", str(work / "replay.s"),
                 "-o", str(work / "replay.o")],
                [linker, "-m", "elf32lriscv", "-Ttext=0x10000", "-Tbss=0x100000",
                 "-e", "act4_add", str(work / "replay.o"), "-o", str(work / "replay.elf")],
            ]
            for command in commands:
                subprocess.run(command, check=True, capture_output=True, text=True, timeout=60)
            with (work / "replay.elf").open("rb") as stream:
                elf = ELFFile(stream)
                cls.segments = [(segment["p_vaddr"], segment.data())
                                for segment in elf.iter_segments() if segment["p_type"] == "PT_LOAD"]
                cls.symbols = {symbol.name: symbol["st_value"]
                               for symbol in elf.get_section_by_name(".symtab").iter_symbols()}

    def test_all_6710_results_and_abi_with_interrupts_initially_off_and_on(self):
        r = self.registers
        total = 0
        for source in self.sources:
            total += len(source.vectors)
            for initial_mie in (0, 8):
                with self.subTest(operation=source.operation, initial_mie=initial_mie):
                    machine = self.Uc(self.arch, self.mode)
                    machine.mem_map(0, 0x210000)
                    machine.mem_map(0x300000, 0x20000)
                    for address, data in self.segments:
                        machine.mem_write(address, data)
                    for index in range(1, 32):
                        machine.reg_write(getattr(r, f"UC_RISCV_REG_X{index}"),
                                          0xA0000000 + index * 0x12345)
                    machine.reg_write(r.UC_RISCV_REG_X2, 0x310000)
                    machine.reg_write(r.UC_RISCV_REG_X1, 0x200000)
                    preserved = {index: machine.reg_read(getattr(r, f"UC_RISCV_REG_X{index}"))
                                 for index in (1, 2, 3, 4, 8, 9, *range(18, 28))}
                    machine.reg_write(r.UC_RISCV_REG_MSTATUS, initial_mie)
                    machine.mem_write(self.symbols["act4_results"], b"\xcc" * (392 * 4))
                    machine.emu_start(self.symbols[f"act4_{source.operation.lower()}"],
                                      0x200000, count=100000)
                    self.assertEqual(machine.reg_read(r.UC_RISCV_REG_PC), 0x200000,
                                     "Native group did not return to its caller")
                    actual = struct.unpack("<" + "I" * len(source.vectors),
                                           machine.mem_read(self.symbols["act4_results"],
                                                            4 * len(source.vectors)))
                    self.assertEqual(actual, tuple(v.expected for v in source.vectors))
                    for index, initial in preserved.items():
                        self.assertEqual(machine.reg_read(getattr(r, f"UC_RISCV_REG_X{index}")),
                                         initial, f"Caller register x{index} was not restored")
                    self.assertEqual(machine.reg_read(r.UC_RISCV_REG_X0), 0)
                    self.assertEqual(machine.reg_read(r.UC_RISCV_REG_MSTATUS) & 8, initial_mie)
        self.assertEqual(total, 6710)


if __name__ == "__main__":
    unittest.main()
