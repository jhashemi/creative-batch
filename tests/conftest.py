import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from make_fixtures import ensure  # noqa: E402

ensure()


@pytest.fixture
def label(record_property):
    """Tag a test with its id from the build prompt and what it checks."""
    def _label(test_id, check, scope="full"):
        record_property("test_id", test_id)
        record_property("check", check)
        record_property("scope", scope)
    return _label


@pytest.fixture
def evidence(record_property):
    return lambda text: record_property("evidence", text)


def blocked(reason):
    pytest.skip("BLOCKED: " + reason)
