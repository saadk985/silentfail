"""Compose a local audit and aggregate individual decisions."""
import os
from datetime import datetime, timezone
from typing import get_args

from . import __version__
from .artifacts import read_bundle, read_intent
from .models import Report, Status
from .rules.contrast import evaluate_contrast


def exit_code(statuses: list[Status], *, technical_error=False) -> int:
    if technical_error:
        return 2
    if "FAIL" in statuses:
        return 1
    if "PASS" not in statuses or "NOT_VERIFIED" in statuses or "WARNING" in statuses:
        return 3
    return 0


def timestamp():
    epoch = os.getenv("SOURCE_DATE_EPOCH")
    now = datetime.now(timezone.utc) if epoch is None else datetime.fromtimestamp(int(epoch), timezone.utc)
    return now.isoformat(timespec="seconds").replace("+00:00", "Z")


def audit(intent_path, analysis, *, clock=timestamp) -> Report:
    intent, intent_digest = read_intent(intent_path)
    evidence, evidence_digest, checks = read_bundle(analysis)
    findings = [evaluate_contrast(intent, evidence, checks)]
    statuses = [f.status for f in findings]
    applied = [f.rule_id for f in findings if f.status != "NOT_APPLICABLE"]
    return Report(
        schema_version="1.0", engine_version=__version__, audit_timestamp=clock(),
        intent_sha256=intent_digest, evidence_sha256=evidence_digest,
        analysis_type=intent.analysis_type, method=intent.method,
        recorded_method_version=evidence.method_version if evidence else None,
        execution_status=evidence.execution_status if evidence else None,
        fit_id=evidence.fit_id if evidence else None, run_id=evidence.run_id if evidence else None,
        recorded_inputs=evidence.inputs if evidence else [],
        artifact_verification=checks, findings=findings,
        counts={s: statuses.count(s) for s in get_args(Status)},
        applied_rules=applied, coverage="APPLICABLE" if applied else "NO_APPLICABLE_CHECKS",
        exit_code=exit_code(statuses),
    )
