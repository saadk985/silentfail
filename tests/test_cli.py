import hashlib
import json
from pathlib import Path
import os
import subprocess

import pytest
import yaml

from silentfail.audit import exit_code
from silentfail.cli import main
from silentfail.models import Report


def run(files, *options):
    intent, analysis, out = map(str, files)
    return main(["audit", "--intent", intent, "--analysis", analysis, "--out", out, *options])


def result(files):
    return Report.model_validate_json((files[2] / "report.json").read_bytes())


def edit(path, **changes):
    obj = json.loads(path.read_bytes())
    path.write_text(json.dumps({**obj, **changes}))


@pytest.mark.parametrize("args", [["--help"], ["audit", "--help"], ["--version"]])
def test_entrypoint(args):
    output = subprocess.check_output(["silentfail", *args], text=True)
    assert "silentfail" in output


def test_reports_and_overwrite(files, capsys):
    intent, bundle, out = files
    assert run(files) == 0
    report = result(files)
    assert report.exit_code == 0 and report.counts["PASS"] == 1
    assert report.applied_rules == ["SF-RNA-001"]
    assert report.intent_sha256 == hashlib.sha256(intent.read_bytes()).hexdigest()
    assert report.evidence_sha256 == hashlib.sha256((bundle / "evidence.json").read_bytes()).hexdigest()
    assert (out / "report.html").is_file()
    (out / "keep").write_text("unrelated")
    intent.write_bytes(Path("cases/bulk_rnaseq/SF-RNA-001/intent_reversed.yaml").read_bytes())
    assert run(files) == 2
    assert "--force" in capsys.readouterr().err
    assert result(files) == report
    assert run(files, "--force") == 1
    assert result(files).findings[0].reason_code == "REVERSED_CONTRAST"
    assert (out / "keep").read_text() == "unrelated"


def test_no_evidence(files):
    (files[1] / "evidence.json").unlink()
    assert run(files) == 3
    report = result(files)
    assert report.evidence_sha256 is None and not report.artifact_verification
    assert report.findings[0].reason_code == "EVIDENCE_MISSING"
    assert report.findings[0].status == "NOT_VERIFIED"


@pytest.mark.parametrize("field", ["analysis_type", "method"])
def test_out_of_domain(files, field, capsys):
    obj = yaml.safe_load(files[0].read_bytes())
    obj[field] = "other"
    files[0].write_text(yaml.safe_dump(obj))
    assert run(files) == 3
    assert "NO_APPLICABLE_CHECKS" in capsys.readouterr().out
    report = result(files)
    assert report.coverage == "NO_APPLICABLE_CHECKS" and not report.applied_rules
    assert report.findings[0].reason_code == "OUT_OF_DOMAIN"
    assert report.counts["NOT_APPLICABLE"] == 1


@pytest.mark.parametrize("file", ["results.tsv", "session.txt"])
@pytest.mark.parametrize("missing", [True, False])
def test_artifact_must_verify(files, file, missing):
    path = files[1] / file
    if missing:
        path.unlink()
    else:
        path.write_bytes(b"changed")
    assert run(files) == 3
    report = result(files)
    status = "MISSING" if missing else "DIGEST_MISMATCH"
    assert report.findings[0].reason_code == f"ARTIFACT_{status}"
    assert report.findings[0].status == "NOT_VERIFIED"
    assert {c.status for c in report.artifact_verification} == {"MATCHED", status}
    assert status in (files[2] / "report.html").read_text()


@pytest.mark.parametrize("target, data", [
    ("intent", "a: ["), ("intent", "a: 1\na: 2"), ("intent", "x" * (2**20 + 1)),
    ("evidence", "bad JSON"), ("evidence", '{"a":1,"a":2}'),
    ("evidence", " " * (2**20 + 1)), ("evidence", '{"a":NaN}'),
])
def test_invalid_files(files, target, data, capsys):
    path = files[0] if target == "intent" else files[1] / "evidence.json"
    path.write_text(data)
    assert run(files) == 2
    assert capsys.readouterr().err and not files[2].exists()


@pytest.mark.parametrize("changes", [
    {"unknown": "x"}, {"schema_version": "2.0"}, {"comparison": {"kind": "factor_contrast"}},
    {"result_artifact": {"path": "../secret", "sha256": "0" * 64}},
    {"result_artifact": {"path": "/absolute", "sha256": "0" * 64}},
    {"result_artifact": {"path": "results.tsv", "sha256": "no"}},
])
def test_schema_and_paths(files, changes):
    edit(files[1] / "evidence.json", **changes)
    assert run(files) == 2 and not files[2].exists()


def test_nested_duplicate_and_missing_field(files):
    evidence = files[1] / "evidence.json"
    original = evidence.read_text()
    evidence.write_text(original.replace('"factor":', '"factor":"a","factor":'))
    assert run(files) == 2
    obj = json.loads(original)
    del obj["comparison"]
    evidence.write_text(json.dumps(obj))
    assert run(files) == 2
    edit(evidence, comparison=None)
    assert run(files) == 3
    assert result(files).findings[0].reason_code == "UNSUPPORTED_COMPARISON_FORM"


def test_protected_output(files):
    intent, bundle, out = files
    assert run((intent, bundle, bundle / "nested"), "--force") == 2
    assert not (bundle / "nested").exists()
    out.symlink_to(bundle)
    assert run(files, "--force") == 2
    assert not (bundle / "report.json").exists()


@pytest.mark.parametrize("name", ["report.json", "report.html"])
def test_existing_or_linked_report(files, name):
    intent, bundle, out = files
    out.mkdir()
    path = out / name
    path.write_text("old")
    assert run(files) == 2 and path.read_text() == "old" and len(list(out.iterdir())) == 1
    path.unlink()
    path.symlink_to(bundle / "results.tsv")
    assert run(files, "--force") == 2 and path.is_symlink()
    path.unlink()
    os.link(intent, path)
    assert run(files, "--force") == 2 and path.samefile(intent)


@pytest.mark.parametrize("statuses, code", [
    ([], 3), (["NOT_APPLICABLE"], 3), (["PASS", "NOT_APPLICABLE"], 0),
    (["PASS", "WARNING"], 3), (["PASS", "NOT_VERIFIED"], 3),
    (["FAIL", "WARNING", "NOT_VERIFIED", "PASS"], 1),
])
def test_exit_precedence(statuses, code):
    assert exit_code(statuses) == code
    assert exit_code(statuses, technical_error=True) == 2


@pytest.mark.parametrize("change", ["missing", "equal", "extra", "version", "duplicate"])
def test_invalid_declaration(files, change):
    path = files[0]
    obj = yaml.safe_load(path.read_bytes())
    if change == "missing":
        del obj["research_question"]
    elif change == "equal":
        obj["research_question"]["comparison"]["denominator"] = "treatment"
    elif change == "extra":
        obj["research_question"]["comparison"]["numrator"] = "control"
    elif change == "version":
        obj["schema_version"] = "2.0"
    text = yaml.safe_dump(obj)
    if change == "duplicate":
        text += "method: DESeq2\n"
    path.write_text(text)
    assert run(files) == 2 and not files[2].exists()


def test_audit_refuses_symlinked_artifact(files):
    result_path = files[1] / "results.tsv"
    result_path.unlink()
    result_path.symlink_to(files[0])
    assert run(files) == 2 and not files[2].exists()


def test_absent_or_nonregular_input(files):
    intent, bundle, out = files
    assert run((intent, bundle / "absent", out)) == 2
    assert run((bundle, bundle, out)) == 2
    intent.unlink()
    assert run(files) == 2 and not out.exists()
