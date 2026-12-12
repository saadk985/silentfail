"""SF-RNA-001 compares directions without interpreting expression values."""
import re

from ..models import Check, Evidence, FactorContrast, Finding, Intent, Observations

LIMITS = [
    "This check relies on the supplied intent and recorded execution. A mistaken declaration can agree with a mistaken analysis.",
    "Hashes bind files to recorded bytes. Consistent hand edits to the comparison and description can go undetected.",
    "Only explicit factor contrasts in supported additive designs are assessed. The audit does not independently verify the original inputs or rerun DESeq2.",
    "Passing does not establish the scientific validity of the analysis.",
]
RECOVER = "Obtain a complete, consistent bundle from the instrumented run and repeat the audit."
REVIEW = "Review the protocol independently. A reversed comparison can be appropriate when intentional. If the declaration is correct, rerun with its explicit contrast and regenerate the evidence."


def _supported(formula: str, declared: str, actual: str) -> bool:
    terms = [t.strip() for t in formula.strip().removeprefix("~").split("+")]
    if not all(re.fullmatch(r"[A-Za-z][A-Za-z0-9._]*", t) for t in terms):
        return False
    return len(terms) == len(set(terms)) and declared in terms and actual in terms


def _consistent(evidence: Evidence, contrast: FactorContrast) -> bool:
    factor, num, den = contrast.factor, contrast.numerator, contrast.denominator
    if len({item.name for item in evidence.inputs}) != len(evidence.inputs):
        return False
    if evidence.factor_levels is not None:
        levels = evidence.factor_levels.get(factor, [])
        if num not in levels or den not in levels or len(set(levels)) != len(levels):
            return False
    description = evidence.reported_comparison_description
    return description is None or description == f"log2 fold change (MLE): {factor} {num} vs {den}"


def evaluate_contrast(intent: Intent, evidence: Evidence | None, checks: list[Check]) -> Finding:
    expected = intent.research_question.comparison
    actual = evidence.comparison if evidence else None
    observations = Observations(
        intended=expected, executed=actual,
        reported_comparison_description=evidence.reported_comparison_description if evidence else None,
    )

    def finding(status, code, title, message, action):
        return Finding(
            rule_id="SF-RNA-001", case_id="SF-RNA-001", rule_version="0.1.0",
            status=status, reason_code=code, title=title, message=message,
            evidence=observations, remediation=action, limitations=LIMITS,
        )

    def unverified(code, explanation):
        return finding("NOT_VERIFIED", code, "Comparison could not be verified", explanation, RECOVER)

    if (intent.analysis_type, intent.method) != ("bulk_rnaseq", "DESeq2"):
        return finding("NOT_APPLICABLE", "OUT_OF_DOMAIN", "No applicable comparison check",
                       "This rule covers bulk RNA-seq with DESeq2 only.",
                       "Use a check designed for the declared analysis and method.")
    if evidence is None:
        return unverified("EVIDENCE_MISSING", "The bundle has no evidence.json.")
    if evidence.execution_status != "COMPLETED":
        return unverified("EXECUTION_INCOMPLETE", "The recorded run did not complete.")
    if (evidence.analysis_type, evidence.method) != (intent.analysis_type, intent.method):
        return unverified("METHOD_MISMATCH", "Recorded method or analysis differs from the declaration.")
    if not isinstance(actual, FactorContrast):
        return unverified("UNSUPPORTED_COMPARISON_FORM", "An explicit three-part factor contrast is required.")
    if not _supported(evidence.model_formula, expected.factor, actual.factor):
        return unverified("UNSUPPORTED_MODEL", "Expected additive main effects including the compared factor.")
    if evidence.results_options.shrinkage != "none":
        return unverified("UNSUPPORTED_RESULT_TRANSFORM", "Only unshrunken results are supported.")

    listed = [evidence.result_artifact, *evidence.supporting_artifacts]
    if len(checks) != len(listed) or any(c.status == "MISSING" for c in checks):
        return unverified("ARTIFACT_MISSING", "One or more required artifact checks are missing.")
    for artifact, check in zip(listed, checks, strict=True):
        if (check.path, check.expected_sha256) != (artifact.path, artifact.sha256):
            return unverified("INCONSISTENT_EVIDENCE", "Verification refers to a different artifact.")
        if check.status != "MATCHED" or check.actual_sha256 != artifact.sha256.lower():
            return unverified("ARTIFACT_DIGEST_MISMATCH", "A file differs from its recorded SHA-256.")
    if not _consistent(evidence, actual):
        return unverified("INCONSISTENT_EVIDENCE", "Check the comparison description, factor levels and uniqueness of input names.")

    intended = (expected.factor, expected.numerator, expected.denominator)
    observed = (actual.factor, actual.numerator, actual.denominator)
    message = f"Declared {expected.describe()}. Recorded {actual.describe()}."
    if intended == observed:
        return finding("PASS", "COMPARISON_MATCHES_INTENT", "Comparison matches the declaration",
                       message, "Confirm that the declaration reflects the study question.")
    if observed == (expected.factor, expected.denominator, expected.numerator):
        return finding("FAIL", "REVERSED_CONTRAST", "Executed comparison reverses declared intent",
                       message + " The numerator and denominator are swapped, reversing the effect direction.", REVIEW)
    if all(a.strip().casefold() == b.strip().casefold() for a, b in zip(intended, observed)):
        message += " Labels differ only by letter case or surrounding whitespace. Matching is exact."
    return finding("FAIL", "COMPARISON_MISMATCH", "Comparison differs from the declaration", message, REVIEW)
