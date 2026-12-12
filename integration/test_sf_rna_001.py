"""Run real DESeq2 twice. Re-read results independently of the R validator."""
import csv
import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from silentfail.models import Report

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "cases/bulk_rnaseq/SF-RNA-001"
FIELDS = ["baseMean", "log2FoldChange", "lfcSE", "stat", "pvalue", "padj"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        rows = list(reader)
    genes = {row.pop("gene_id"): row for row in rows}
    assert len(genes) == len(rows) == 400
    assert all(genes)
    return genes


def check_numbers(root):
    criteria = yaml.safe_load((CASE / "case.yaml").read_bytes())["pre_registered_criterion"]
    truth = table(root / "input/simulation_truth.tsv")
    reverse = table(root / "flawed/results.tsv")
    forward = table(root / "corrected/results.tsv")
    assert truth.keys() == reverse.keys() == forward.keys()
    assert list(reverse) == list(forward) == sorted(truth)
    informative = selected = concordant = 0
    finite = dict.fromkeys(FIELDS, 0)
    for gene, simulated in truth.items():
        a, b = reverse[gene], forward[gene]
        assert list(a) == list(b) == FIELDS
        for key in FIELDS:
            if "NA" in (a[key], b[key]):
                assert a[key] == b[key] == "NA"
                continue
            actual, corrected = float(a[key]), float(b[key])
            expected = -corrected if key in {"log2FoldChange", "stat"} else corrected
            if not (math.isfinite(actual) and math.isfinite(expected)):
                assert actual == expected
                continue
            assert abs(actual - expected) <= criteria["abs_tolerance"], (gene, key, actual, expected)
            finite[key] += 1
        effects = [row["log2FoldChange"] for row in (a, b)]
        x, y = [float(v) if v != "NA" else math.nan for v in effects]
        paired = math.isfinite(x) and math.isfinite(y)
        if paired and min(abs(x), abs(y)) > criteria["near_zero"]:
            assert x * y < 0
            informative += 1
        if (simulated["label"] == criteria["truth_label"]
                and float(simulated["control_mean"]) >= criteria["min_control_mean"]
                and float(simulated["true_log2_fc"]) >= criteria["min_true_log2_fc"]):
            selected += 1
            concordant += int(paired and x < 0 < y)
    assert min(informative, *finite.values()) >= criteria["min_informative"]
    assert selected >= criteria["min_subset_size"]
    assert concordant / selected >= criteria["min_concordance"]


def check_bundles(root):
    inputs = {name: sha(root / "input" / f"{name}.tsv") for name in ("counts", "metadata")}
    records = []
    for name, num, den in [("flawed", "control", "treatment"), ("corrected", "treatment", "control")]:
        bundle = root / name
        record = json.loads((bundle / "evidence.json").read_bytes())
        records.append(record)
        assert record["execution_status"] == "COMPLETED"
        assert record["method_version"] == "1.46.0"
        assert record["comparison"] == {
            "kind": "factor_contrast", "factor": "condition", "numerator": num, "denominator": den,
        }
        assert record["reported_comparison_description"] == f"log2 fold change (MLE): condition {num} vs {den}"
        assert record["factor_levels"] == {"condition": ["control", "treatment"]}
        assert record["model_formula"].replace(" ", "") == "~condition"
        assert record["results_options"] == {
            "alpha": 0.1, "lfc_threshold": 0, "alt_hypothesis": "greaterAbs",
            "p_adjust_method": "BH", "independent_filtering": True,
            "cooks_cutoff": True, "shrinkage": "none",
        }
        assert {x["name"]: x["sha256"] for x in record["inputs"]} == inputs
        assert record["result_artifact"] == {"path": "results.tsv", "sha256": sha(bundle / "results.tsv")}
        assert record["supporting_artifacts"] == [
            {"path": "session_info.txt", "role": "session_info", "sha256": sha(bundle / "session_info.txt")}
        ]
        assert "DESeq2_1.46.0" in (bundle / "session_info.txt").read_text()
        assert b"\r" not in (bundle / "results.tsv").read_bytes()
    first, second = records
    assert first["fit_id"] and first["fit_id"] == second["fit_id"]
    assert first["run_id"] != second["run_id"]


def check_audit(root, bundle, label, code, status, reason, intent="intent.yaml"):
    out = root / "reports" / label
    process = subprocess.run(
        ["silentfail", "audit", "--intent", CASE / intent, "--analysis", root / bundle, "--out", out],
        capture_output=True, text=True,
    )
    assert process.returncode == code, (process.stdout, process.stderr)
    result = Report.model_validate_json((out / "report.json").read_bytes())
    assert result.exit_code == code and result.counts[status] == 1
    finding, = result.findings
    assert (finding.status, finding.reason_code) == (status, reason)
    assert reason in process.stdout and reason in (out / "report.html").read_text()
    if status in {"FAIL", "PASS"}:
        assert len(result.artifact_verification) == 2
        assert all(c.status == "MATCHED" for c in result.artifact_verification)
    return finding


@pytest.mark.integration
def test_real_reproduction(tmp_path):
    if not (ROOT / "environment/.r/bin/Rscript").exists() and not shutil.which("Rscript"):
        pytest.skip("Rscript unavailable. Install the locked environment first.")
    roots = [tmp_path / "first", tmp_path / "second"]
    for root in roots:
        subprocess.run(["bash", CASE / "reproduce.sh", root], check=True, cwd=ROOT)
        check_bundles(root)
        check_numbers(root)
    first, second = roots
    files = ["input/counts.tsv", "input/metadata.tsv", "input/simulation_truth.tsv",
             "flawed/results.tsv", "corrected/results.tsv"]
    original = {p: sha(first / p) for p in files}
    assert original == {p: sha(second / p) for p in files}

    failure = check_audit(first, "flawed", "flawed", 1, "FAIL", "REVERSED_CONTRAST")
    assert "swapped" in failure.message and "treatment vs control" in failure.message
    match = check_audit(first, "corrected", "corrected", 0, "PASS", "COMPARISON_MATCHES_INTENT")
    alternative = check_audit(first, "flawed", "alternative", 0, "PASS",
                              "COMPARISON_MATCHES_INTENT", "intent_reversed.yaml")
    assert failure.limitations == match.limitations == alternative.limitations
    altered = shutil.copytree(first / "corrected", first / "altered")
    with (altered / "results.tsv").open("ab") as stream:
        stream.write(b"altered\n")
    check_audit(first, "altered", "tampered", 3, "NOT_VERIFIED", "ARTIFACT_DIGEST_MISMATCH")
    (altered / "evidence.json").unlink()
    check_audit(first, "altered", "absent", 3, "NOT_VERIFIED", "EVIDENCE_MISSING")
    assert original == {p: sha(first / p) for p in files}
