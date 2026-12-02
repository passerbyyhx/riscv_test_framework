"""Translate the pinned ACT4 RV32I ALU tests to standalone replay vectors."""

from dataclasses import dataclass
from hashlib import sha256
import operator
from pathlib import Path
import re


SOURCE_COMMIT = "6e6e76cf3e83e96c91aaa40e251b246eaa41d7d6"
# Pin both the source bytes and the number of actual test instructions. The
# source's SIGUPD_COUNT also allocates extra framework signature space.
_SOURCES = {
    "ADD": (392, "6831bc1b0b1fcba604e5c59e94af20aa9e7f30a5d413674534a7e7cd51bd00a3"),
    "SUB": (392, "c70f535a9e812cb85b86f38c151692f8499ad405a13c28f46ffd8c539b3c0019"),
    "AND": (392, "1d039320bb69a1b25bb93b4e7e68dc25832b87b24b892c917fa825859345a546"),
    "OR": (392, "8a9115d95730836d1e85964f1d6bf4ec63599cfe51bce358bf88ab88fca27b4f"),
    "XOR": (392, "5c31482b58ec284e2541cf83dfe68e9af71631140758959a0a67a0b3a97c2e38"),
    "SLL": (392, "093ad34f9a731c7ff3bf625a02af705aafb584671e59ccb8ef8f6bda75ddeeb9"),
    "SRL": (392, "faab780a1ef2eed6c334682e514bc4c31a6e9e1739bdff4a9c5b1fd3bcf0359b"),
    "SRA": (392, "092d4af768f3078b466c9cc8755196505e5dd5ceb6f4735be00815022ad6e99a"),
    "SLT": (388, "e1c89454f64757761f3ca241c4cf380947ae1b9cf84365161fbb616a7a05a210"),
    "SLTU": (388, "488ae9233e67bea9b2f02b81b5eec07722857bc44432b7115904b897db3e6311"),
    "ADDI": (368, "0d3694b0557503ad4ac60ddf8b5be6792521cdb3166bf8ee51af25149bcbf464"),
    "ANDI": (368, "3578b16fae6538f510b12ac021313d8e40a25b4427baf6b6d88a0da13d6632b7"),
    "ORI": (368, "d57f0302ab55687d1de6a49863bd637577aa2881106103ddf188be70fe976bb4"),
    "XORI": (368, "dc3de578c53465cac3c079e8204f120f0130b42150ec8648ac7a7e7df916834d"),
    "SLLI": (198, "920e3e40cdcb08eb878c2507bf80897811a62d11517b24af70e7d74d5e791fe8"),
    "SRLI": (198, "eacb9bf76e6cbd4afedcd809e2b42c0e3f62fcfbd705957525be1155c8356528"),
    "SRAI": (198, "1f88d37f7064b1095d4a10ce6a36566207b506eb88e953efa458549be4d0a5ea"),
    "SLTI": (366, "a6c0a4ddd49436356e35fc4ea1ad5d9befceff590af9a827106e0e409a22d980"),
    "SLTIU": (366, "b85c30952d8dff1c1d8c37dfd5d1fcd4b27287607c362e581d3b1dad47894039"),
}
SOURCE_OPERATIONS = tuple(_SOURCES)
SOURCE_CASE_COUNTS = {op: record[0] for op, record in _SOURCES.items()}
SOURCE_SHA256 = {op: record[1] for op, record in _SOURCES.items()}

_IMMEDIATE_BASE_OP = {
    "ADDI": "ADD", "ANDI": "AND", "ORI": "OR", "XORI": "XOR",
    "SLLI": "SLL", "SRLI": "SRL", "SRAI": "SRA", "SLTI": "SLT", "SLTIU": "SLTU",
}
_SHIFT_IMMEDIATES = frozenset(("SLLI", "SRLI", "SRAI"))
_WORD_MASK = 0xFFFFFFFF
_REG = r"x(3[01]|[12][0-9]|[0-9])"
_LABEL = r"([a-zA-Z_][a-zA-Z_0-9]*)"
_MOVE = re.compile(rf"mv {_REG}, {_REG}")
_LOAD = re.compile(rf"RVTEST_TESTDATA_LOAD_INT\({_REG}, {_REG}\)")
_LOAD_COMMENT = re.compile(rf"load (rs[12]): {_REG} = (0x[0-9a-f]{{1,8}})")
_SIGUPD = re.compile(rf"RVTEST_SIGUPD\({_REG}, {_REG}, {_REG}, {_REG}, {_LABEL}, {_LABEL}\)")
_WORD = re.compile(r"\.word (0x[0-9a-f]{1,8})")
_TEST_STRING = re.compile(rf'{_LABEL}_str: \.string .*test: ([0-9]+); .*')


@dataclass(frozen=True)
class SourceVector:
    """One original instruction, its effective operands, and its RV32 result."""

    a: int
    b: int
    expected: int
    flags: int
    label: str
    rd: int
    rs1: int
    rs2: int | None
    immediate: int | None
    source_line: int


@dataclass(frozen=True)
class SourceVectors:
    operation: str
    source_path: Path
    source_sha256: str
    vectors: tuple[SourceVector, ...]


def _signed_word(value: int) -> int:
    return value - (1 << 32) if value & (1 << 31) else value


_RESULT = {
    "ADD": operator.add,
    "SUB": operator.sub,
    "AND": operator.and_,
    "OR": operator.or_,
    "XOR": operator.xor,
    "SLL": lambda a, b: a << (b & 31),
    "SRL": lambda a, b: a >> (b & 31),
    "SRA": lambda a, b: _signed_word(a) >> (b & 31),
    "SLT": lambda a, b: int(_signed_word(a) < _signed_word(b)),
    "SLTU": lambda a, b: int(a < b),
}


def _translate(source: str, operation: str, count: int) -> tuple[SourceVector, ...]:
    lines = source.splitlines()
    code_start, code_end, data_start, data_words, data_strings, data_end = (
        lines.index(marker)
        for marker in (
            "RVTEST_BEGIN", "RVTEST_CODE_END", "RVTEST_DATA_BEGIN",
            "// Test data", "// Testcase strings", "RVTEST_DATA_END",
        )
    )
    if not code_start < code_end < data_start < data_words < data_strings < data_end:
        raise ValueError("Unexpected ACT4 code or data section order.")

    words = []
    for line in lines[data_words + 1:data_strings]:
        if line.strip():
            match = _WORD.fullmatch(line.strip())
            if match is None:
                raise ValueError(f"Unsupported test data directive: {line!r}")
            words.append(int(match[1], 16))

    immediate_op = operation in _IMMEDIATE_BASE_OP
    loads_per_case = 1 if immediate_op else 2
    if len(words) != count * loads_per_case:
        raise ValueError(f"Expected {count * loads_per_case} test data words, got {len(words)}.")

    strings = []
    for line in lines[data_strings + 1:data_end]:
        if line.strip() and not line.lstrip().startswith("//"):
            match = _TEST_STRING.fullmatch(line.strip())
            if match is None:
                raise ValueError(f"Unsupported testcase string: {line!r}")
            strings.append((match[1], int(match[2])))

    mnemonic = operation.lower()
    operand_pattern = r"(-?[0-9]+)" if immediate_op else _REG
    instruction = re.compile(rf"{mnemonic} {_REG}, {_REG}, {operand_pattern}")
    label_pattern = re.compile(rf"(I_{mnemonic}_[a-zA-Z_0-9]+):")
    code = []
    for offset in range(code_start + 1, code_end):
        executable, _, comment = lines[offset].partition("#")
        executable = executable.strip()
        if executable and not executable.startswith("//"):
            code.append((offset + 1, executable, comment.strip()))

    # RVTEST_BEGIN initializes the integer data pointer to x3. The framework
    # can move it and the signature helpers out of a testcase's register set.
    registers = {"signature pointer": 2, "link pointer": 5, "temp": 4, "data pointer": 3}
    vectors = []
    labels = set()
    position = 0
    while position < len(code):
        line_number, text, comment = code[position]
        move = _MOVE.fullmatch(text)
        if move:
            destination, original = map(int, move.groups())
            if comment == "restore signature pointer to default register for teardown":
                # With no further testcase, teardown may overwrite another
                # helper register that happened to move to x2.
                if (destination, original) != (2, registers["signature pointer"]) or position != len(code) - 1:
                    raise ValueError(f"Invalid signature pointer restore at line {line_number}.")
                break
            role = next((name for name, register in registers.items() if register == original), None)
            if (
                role is None
                or destination in (0, *registers.values())
                or comment != f"switch {role} register to avoid conflict with test"
            ):
                raise ValueError(f"Unsupported framework register move at line {line_number}.")
            registers[role] = destination
            position += 1
            continue

        block = code[position:position + loads_per_case + 3]
        if len(block) != loads_per_case + 3 or len(vectors) >= count:
            raise ValueError(f"Unexpected testcase at line {line_number}.")
        effective = {0: 0}
        load_destinations = []
        for index, (load_line, load_text, load_comment) in enumerate(block[:loads_per_case]):
            load = _LOAD.fullmatch(load_text)
            note = _LOAD_COMMENT.fullmatch(load_comment)
            if load is None or note is None:
                raise ValueError(f"Unsupported operand load at line {load_line}.")
            pointer, destination = map(int, load.groups())
            value = words[len(vectors) * loads_per_case + index]
            if (
                pointer != registers["data pointer"]
                or destination in registers.values()
                or note[1] != f"rs{index + 1}"
                or int(note[2]) != destination
                or int(note[3], 16) != value
            ):
                raise ValueError(f"Operand load and test data disagree at line {load_line}.")
            load_destinations.append(destination)
            # x0 discards writes. Other aliases see the most recent load.
            if destination:
                effective[destination] = value

        (label_line, label_text, _), (op_line, op_text, _), (sig_line, sig_text, _) = block[loads_per_case:]
        label = label_pattern.fullmatch(label_text)
        if label is None or label[1] in labels:
            raise ValueError(f"Invalid or repeated testcase label at line {label_line}.")
        target = instruction.fullmatch(op_text)
        if target is None:
            raise ValueError(f"Expected an RV32I {operation} instruction at line {op_line}.")
        rd, rs1, operand = map(int, target.groups())
        rs2 = None if immediate_op else operand
        if load_destinations != ([rs1] if immediate_op else [rs1, rs2]) or rd in registers.values():
            raise ValueError(f"Instruction registers disagree with initialization at line {op_line}.")
        if immediate_op:
            bounds = (0, 31) if operation in _SHIFT_IMMEDIATES else (-2048, 2047)
            if not bounds[0] <= operand <= bounds[1]:
                raise ValueError(f"Immediate outside the encoding range at line {op_line}.")

        signature = _SIGUPD.fullmatch(sig_text)
        if (
            signature is None
            or tuple(map(int, signature.groups()[:4])) != (
                registers["signature pointer"], registers["link pointer"], registers["temp"], rd
            )
            or signature[5] != label[1]
            or signature[6] != f"{label[1]}_str"
        ):
            raise ValueError(f"Signature update does not match the instruction at line {sig_line}.")

        a = effective[rs1]
        b = operand & _WORD_MASK if immediate_op else effective[operand]
        compute = _RESULT[_IMMEDIATE_BASE_OP.get(operation, operation)]
        expected = compute(a, b) & _WORD_MASK if rd else 0
        flags = int(rs1 == 0) | (int(rs2 == 0) << 1) | (int(rd == 0) << 2)
        vectors.append(SourceVector(
            a, b, expected, flags, label[1], rd, rs1, rs2, operand if immediate_op else None, op_line
        ))
        labels.add(label[1])
        position += len(block)

    if len(vectors) != count or strings != [(v.label, i) for i, v in enumerate(vectors, 1)]:
        raise ValueError("Translated testcase count or signature labels disagree with source.")
    return tuple(vectors)


def load_source_vectors(source_root: Path, operation: str) -> SourceVectors:
    """Read the pinned RV32I test from an ACT4 checkout and translate its cases."""
    if operation not in _SOURCES:
        raise ValueError(f"Unsupported ACT4 source operation: {operation!r}")
    count, expected_hash = _SOURCES[operation]
    path = Path(source_root) / "tests" / "rv32i" / "I" / f"I-{operation.lower()}-00.S"
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    if digest != expected_hash:
        raise ValueError(f"SHA-256 mismatch for {path}: expected {expected_hash}, got {digest}")
    vectors = _translate(raw.decode("ascii"), operation, count)
    return SourceVectors(operation, path, digest, vectors)
