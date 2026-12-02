"""Project paths independent of shell activation and current working directory."""
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]

def results_root():
    return Path(os.environ.get("RISCV_TEST_RESULTS", ROOT / "results")).expanduser().resolve()

def cache_root():
    return Path(os.environ.get("RISCV_TEST_CACHE", ROOT / ".cache")).expanduser().resolve()
