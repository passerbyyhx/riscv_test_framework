"""Regression checks for pinned input bytes and previously independent signatures."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from source_vectors import SOURCE_CASE_COUNTS, SOURCE_OPERATIONS, load_source_vectors

ROOT = Path(__file__).resolve().parents[1] / "sources" / "act4"
# Archived independent RV32 emulator signatures from the preceding source-mode
# validation. These are not presented as fresh board execution evidence.
REFERENCE_SIGNATURE_HASHES = {'ADD': 'fdfee9efa34182cb51fcd2e1865d8bbd37694665dafdaf284204f07a3316fd40',
 'SUB': '290eaee52006b0213336484cea735d98352d1ec7914283476cf120d1f40d44af',
 'AND': '6e6305840cfd34dd6d0042862845ba1728ab791c20fd8599ca3afc091979d085',
 'OR': 'b24177eb0c99d4ca17fd1b55e7c527b0949c3f5d9128283df2f50db0fad0a715',
 'XOR': '7b6456745c7d809275d3de93d9684785ba1972b8829beaf829b5c1a45992d336',
 'SLL': 'a063294cb82453c7f6cbccb15cb882c0f61bd2a3653d7ccbdbdf182382445417',
 'SRL': '10f53d44631a6424c63ad05c214060f716a417666f4776495154823371c103e7',
 'SRA': '40c6713025d6a76cb835fe46be9f25f20683ab1f0acc210f7c92fb1f2bcc7cde',
 'SLT': 'bc161481478ead529a76d93c6f764e98def9e1f5bd11427040050d2dd63cbedd',
 'SLTU': '2cf535ab420234eb89e168519e3bdbb0b123f79dd3f3943d3376700bcc1d0f3e',
 'ADDI': '34ae0e2379774e460a1a2bc372d8dadd0dc208339181854033b32b730c385e7e',
 'ANDI': '8dd7fb2cdc719c923ee1a0363d5f00c07c16fe96e70f09902e3dc30085d47978',
 'ORI': 'e537dda0015fbedd628f25b156a698f3528e48aba64a75835c9daf9f4235c180',
 'XORI': '8a15059c5dbcf076cb06678a27585b59683514b9b4f51711251f065fc05b269e',
 'SLLI': 'e7aa9b3075bae7c117f460c6a6b7858812f6e2dc3354f1fc9d02ee21a5448b98',
 'SRLI': '3f6d71472ce9e44a9c340bbf0b94b27033922988b99e646ed2a993c4c6558f81',
 'SRAI': 'b8dc0e6275c35f19c2e474aaeca0d8aee1b3f6b6503db56a27520d25f25d6a5a',
 'SLTI': '4b285b33a80ac65e45fe358ac9d34f9b6a8ba39c5a7cfdd845c23de71c67cd6f',
 'SLTIU': '084d8c2312c1fdc5314cb5ce1636bf174052da35cac46f45cd424d3b09a13bf4'}


class SourceVectorTests(unittest.TestCase):
    def test_all_19_sources_have_6710_cases_and_match_reference_signatures(self):
        self.assertEqual(len(SOURCE_OPERATIONS), 19)
        self.assertEqual(sum(SOURCE_CASE_COUNTS.values()), 6710)
        for operation in SOURCE_OPERATIONS:
            with self.subTest(operation=operation):
                source = load_source_vectors(ROOT, operation)
                self.assertEqual(len(source.vectors), SOURCE_CASE_COUNTS[operation])
                signature = "".join(f"{v.expected:08x}\n" for v in source.vectors)
                self.assertEqual(sha256(signature.encode("ascii")).hexdigest(),
                                 REFERENCE_SIGNATURE_HASHES[operation])

    def test_zero_register_and_same_register_operand_initialization(self):
        vectors = load_source_vectors(ROOT, "ADD").vectors
        self.assertEqual((vectors[0].rs1, vectors[0].a), (0, 0))
        self.assertEqual((vectors[6].rd, vectors[6].expected), (0, 0))
        alias = vectors[-1]
        self.assertEqual((alias.rd, alias.rs1, alias.rs2), (31, 31, 31))
        self.assertEqual((alias.a, alias.b, alias.expected),
                         (0x54308B8F, 0x54308B8F, 0xA861171E))

    def test_negative_immediate_keeps_encoded_value(self):
        vector = load_source_vectors(ROOT, "ADDI").vectors[1]
        self.assertEqual((vector.rd, vector.rs1, vector.rs2, vector.immediate,
                          vector.b, vector.expected),
                         (6, 1, None, -293, 0xFFFFFEDB, 0x18B7F64F))

    def test_unpinned_source_bytes_are_rejected(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "tests/rv32i/I/I-add-00.S"
            target.parent.mkdir(parents=True)
            target.write_bytes((ROOT / "tests/rv32i/I/I-add-00.S").read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                load_source_vectors(root, "ADD")

    def test_unsupported_operation_is_not_silently_counted(self):
        with self.assertRaises(ValueError):
            load_source_vectors(ROOT, "CSRRW")


if __name__ == "__main__":
    unittest.main()
