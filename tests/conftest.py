"""Small invented unit fixtures only. These files never stand in for a scientific run."""
import shutil
from pathlib import Path

import pytest

CASE = Path("cases/bulk_rnaseq/SF-RNA-001")


@pytest.fixture
def files(tmp_path):
    bundle = tmp_path / "analysis"
    bundle.mkdir()
    shutil.copyfile("tests/fixtures/simulated.json", bundle / "evidence.json")
    (bundle / "results.tsv").write_bytes(b"simulated result")
    (bundle / "session.txt").write_bytes(b"simulated session")
    intent = tmp_path / "intent.yaml"
    shutil.copyfile(CASE / "intent.yaml", intent)
    return intent, bundle, tmp_path / "reports"
