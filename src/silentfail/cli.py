"""Command line entry point."""
import argparse
import sys
from pathlib import Path

from pydantic import ValidationError

from . import __version__
from .audit import audit
from .models import FactorContrast
from .reporting import write_reports


def main(argv=None):
    parser = argparse.ArgumentParser(prog="silentfail", description="Check declared analysis intent locally.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    audit_parser = parser.add_subparsers(required=True).add_parser(
        "audit", help="check one DESeq2 execution bundle",
        description="Write offline reports. Exit 0 matches, 1 mismatch, 2 technical error, 3 inconclusive.",
    )
    audit_parser.add_argument("--intent", required=True, type=Path, help="versioned YAML declaration")
    audit_parser.add_argument("--analysis", required=True, type=Path, help="analysis bundle directory")
    audit_parser.add_argument("--out", required=True, type=Path, help="separate report directory")
    audit_parser.add_argument("--force", action="store_true", help="replace only report.json and report.html")
    args = parser.parse_args(argv)
    try:
        report = audit(args.intent, args.analysis)
        write_reports(report, args.out, args.analysis, args.intent, args.force)
    except Exception as exc:
        if isinstance(exc, ValidationError):
            first = exc.errors(include_input=False, include_url=False)[0]
            error = f"{'.'.join(map(str, first['loc']))} — {first['msg']}"
        else:
            error = f"{type(exc).__name__} — {exc}"
        print(f"Audit error: {error!r}", file=sys.stderr)
        return 2

    print(f"SilentFail v{__version__}  |  {report.analysis_type!r} / {report.method!r}")
    print(f"Recorded execution: {report.execution_status!r}")
    if not report.applied_rules:
        print(report.coverage)
    for f in report.findings:
        print(f"[{f.status}] {f.rule_id}  {f.reason_code} — {f.title}")
        print(f"  Intended: {f.evidence.intended.describe()!r}")
        if isinstance(f.evidence.executed, FactorContrast):
            print(f"  Executed: {f.evidence.executed.describe()!r}")
    for artifact in report.artifact_verification:
        print(f"  {artifact.path!r}: {artifact.status}")
    print("This audit does not establish overall scientific validity. See report.json and report.html.")
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
