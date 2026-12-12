"""Version 1 file contracts. Preserve the exact spelling of identifiers."""
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Label = Annotated[str, Field(pattern=r"\S", max_length=1024)]
Digest = Annotated[str, Field(pattern=r"^[a-fA-F0-9]{64}$")]
Status = Literal["PASS", "FAIL", "WARNING", "NOT_VERIFIED", "NOT_APPLICABLE"]
Reason = Literal[
    "OUT_OF_DOMAIN", "EVIDENCE_MISSING", "EXECUTION_INCOMPLETE", "METHOD_MISMATCH",
    "UNSUPPORTED_COMPARISON_FORM", "UNSUPPORTED_MODEL", "UNSUPPORTED_RESULT_TRANSFORM",
    "ARTIFACT_MISSING", "ARTIFACT_DIGEST_MISMATCH", "INCONSISTENT_EVIDENCE",
    "COMPARISON_MATCHES_INTENT", "REVERSED_CONTRAST", "COMPARISON_MISMATCH",
]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Versioned(Record):
    schema_version: Literal["1.0"]


class Comparison(Record):
    factor: Label
    numerator: Label
    denominator: Label

    @model_validator(mode="after")
    def distinct(self) -> Self:
        if self.numerator == self.denominator:
            raise ValueError("numerator and denominator must differ")
        return self

    def describe(self) -> str:
        return f"{self.factor} / {self.numerator} vs {self.denominator}"


class Question(Record):
    comparison: Comparison


class Intent(Versioned):
    analysis_type: Label
    method: Label
    research_question: Question


class FactorContrast(Comparison):
    kind: Literal["factor_contrast"]


class Unsupported(Record):
    kind: Literal["unsupported"]
    form: Label


class Options(Record):
    alpha: float = Field(gt=0, lt=1)
    lfc_threshold: float = Field(ge=0)
    alt_hypothesis: Label
    p_adjust_method: Label
    independent_filtering: bool
    cooks_cutoff: bool | Annotated[float, Field(ge=0)]
    shrinkage: Label


class Input(Record):
    name: Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]*$")]
    sha256: Digest


class Artifact(Record):
    path: Label
    sha256: Digest


class Supporting(Artifact):
    role: Label


class Evidence(Versioned):
    analysis_type: Label
    method: Label
    method_version: Label
    execution_status: Label
    model_formula: Label
    comparison: Annotated[FactorContrast | Unsupported, Field(discriminator="kind")] | None
    results_options: Options
    result_artifact: Artifact
    run_id: Label | None = None
    fit_id: Label | None = None
    factor_levels: dict[Label, list[Label]] | None = None
    reported_comparison_description: Label | None = None
    inputs: list[Input] = Field(default_factory=list)
    supporting_artifacts: list[Supporting] = Field(default_factory=list)


class Check(Record):
    path: Label
    role: Label
    expected_sha256: Digest
    actual_sha256: Digest | None
    status: Literal["MATCHED", "MISSING", "DIGEST_MISMATCH"]


class Observations(Record):
    intended: Comparison
    executed: FactorContrast | Unsupported | None
    reported_comparison_description: Label | None


class Finding(Record):
    rule_id: Literal["SF-RNA-001"]
    case_id: Literal["SF-RNA-001"]
    rule_version: Literal["0.1.0"]
    status: Status
    reason_code: Reason
    title: Label
    message: str
    evidence: Observations
    remediation: str
    limitations: list[str]


class Report(Versioned):
    engine_version: Label
    audit_timestamp: Label
    intent_sha256: Digest
    evidence_sha256: Digest | None
    analysis_type: Label
    method: Label
    recorded_method_version: Label | None
    execution_status: Label | None
    fit_id: Label | None
    run_id: Label | None
    recorded_inputs: list[Input]
    artifact_verification: list[Check]
    findings: list[Finding]
    counts: dict[Status, int]
    applied_rules: list[str]
    coverage: Literal["APPLICABLE", "NO_APPLICABLE_CHECKS"]
    exit_code: Literal[0, 1, 3]


class Criterion(Record):
    subset: Label
    truth_label: Literal["up"]
    min_control_mean: float = Field(gt=0)
    min_true_log2_fc: float = Field(gt=0)
    min_subset_size: int = Field(gt=0)
    expectation: Label
    min_concordance: float = Field(gt=0, le=1)
    min_informative: int = Field(gt=0)
    near_zero: float = Field(gt=0)
    abs_tolerance: float = Field(gt=0)


class Case(Versioned):
    id: Label
    version: Label
    title: Label
    author: Label
    analysis_type: Label
    method: Label
    categories: list[Label] = Field(min_length=1)
    rule_class: Literal["deterministic", "conditional", "heuristic", "manual_review"]
    review_status: Literal["draft", "internally_reproduced", "independently_reviewed", "deprecated"]
    required_evidence: list[Label] = Field(min_length=1)
    pre_registered_criterion: Criterion
    rule_id: Label


SCHEMAS = {"intent": Intent, "evidence": Evidence, "finding": Finding, "report": Report, "case": Case}


if __name__ == "__main__":
    import json
    from pathlib import Path

    for name, model in SCHEMAS.items():
        target = Path("schemas") / f"{name}-v1.schema.json"
        target.write_text(json.dumps(model.model_json_schema(), indent=2) + "\n", encoding="utf-8")
