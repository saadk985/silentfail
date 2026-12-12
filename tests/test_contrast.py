import json
from pathlib import Path

import pytest

from silentfail.artifacts import read_bundle, read_intent
from silentfail.models import Evidence
from silentfail.rules.contrast import evaluate_contrast

PASS = ("PASS", "COMPARISON_MATCHES_INTENT")
REVERSE = ("FAIL", "REVERSED_CONTRAST")
OTHER = ("FAIL", "COMPARISON_MISMATCH")


@pytest.fixture
def decide(files):
    path, bundle, _ = files
    evidence, _, checks = read_bundle(bundle)
    intent, _ = read_intent(path)

    def run(expected, *, changes=None, comparison=None, artifacts=checks):
        obj = evidence.model_dump()
        if comparison:
            obj["comparison"].update(comparison)
        obj.update(changes or {})
        result = evaluate_contrast(intent, Evidence.model_validate(obj), artifacts)
        if isinstance(expected, str):
            expected = ("NOT_VERIFIED", expected)
        assert (result.status, result.reason_code) == expected
        assert result.rule_version == "0.1.0"
        assert result.remediation and result.limitations and result.message
        return result

    return run


@pytest.mark.parametrize("formula", ["~ condition", "condition", " ~batch+ condition ", "condition + site_1"])
def test_direction(decide, formula):
    changes = {"model_formula": formula}
    decide(PASS, changes=changes)
    failed = decide(REVERSE, changes=changes, comparison={"numerator": "control", "denominator": "treatment"})
    assert "swapped" in failed.message
    assert failed.evidence.executed.numerator == failed.evidence.intended.denominator
    decide(OTHER, changes=changes, comparison={"numerator": "third"})


@pytest.mark.parametrize("formula", [
    "~ batch", "~ batch:condition", "~condition * batch", "~ 0 + condition", "~condition -1",
    "~ I(batch) + condition", "~ offset(depth) + condition", "condition + (1|group)",
    "condition + condition", "~condition +", "~~condition", "condition + 1", "condition + -batch",
])
def test_unsupported_models(decide, formula):
    decide("UNSUPPORTED_MODEL", changes={"model_formula": formula})


@pytest.mark.parametrize("actual", ["Treatment", " treatment", "TREATMENT  "])
def test_exact_labels(decide, actual):
    finding = decide(OTHER, comparison={"numerator": actual})
    assert "case or surrounding whitespace" in finding.message
    assert finding.evidence.executed.numerator == actual


def test_different_factor(decide):
    decide(OTHER, changes={"model_formula": "batch + condition"}, comparison={"factor": "batch"})
    decide("UNSUPPORTED_MODEL", comparison={"factor": "batch"})


@pytest.mark.parametrize("form", ["name", "numeric", "list", "default", "coef", "other", None])
def test_unsupported_forms(decide, form):
    recorded = {"kind": "unsupported", "form": form} if form else None
    decide("UNSUPPORTED_COMPARISON_FORM", changes={"comparison": recorded})


@pytest.mark.parametrize("changes, reason", [
    ({"execution_status": "FAILED"}, "EXECUTION_INCOMPLETE"),
    ({"method": "limma"}, "METHOD_MISMATCH"),
    ({"analysis_type": "other"}, "METHOD_MISMATCH"),
    ({"factor_levels": {"condition": ["untreated", "treated"]}}, "INCONSISTENT_EVIDENCE"),
    ({"reported_comparison_description": "log2 fold change (MLE): condition control vs treatment"},
     "INCONSISTENT_EVIDENCE"),
])
def test_inadequate_evidence(decide, changes, reason):
    decide(reason, changes=changes)


def test_no_checks_or_shrunken(decide):
    decide("ARTIFACT_MISSING", artifacts=[])
    options = json.loads(Path("tests/fixtures/simulated.json").read_text())["results_options"]
    decide("UNSUPPORTED_RESULT_TRANSFORM", changes={"results_options": dict(options, shrinkage="normal")})


def test_consistent_hand_edits_are_undetectable(decide):
    description = "log2 fold change (MLE): condition control vs treatment"
    finding = decide(REVERSE, changes={"reported_comparison_description": description},
                     comparison={"numerator": "control", "denominator": "treatment"})
    assert "hand edits" in " ".join(finding.limitations)


def test_contradictory_input_provenance(decide):
    inputs = [{"name": "counts", "sha256": digit * 64} for digit in "01"]
    decide("INCONSISTENT_EVIDENCE", changes={"inputs": inputs})
