import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kbrag.corpus import load_kb  # noqa: E402


@pytest.fixture(scope="session")
def chunks():
    return load_kb(ROOT / "kb")


@pytest.fixture(scope="session")
def root():
    return ROOT
