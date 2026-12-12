"""Offline reports. No bundle content is interpreted as markup or code."""
import os
import secrets
import stat
from html import escape
from pathlib import Path

from .artifacts import AuditError
from .models import FactorContrast, Report

STYLE = """
* { box-sizing: border-box }
body { margin: 0; color: #192838; background: #f3f6f8; font: 16px/1.55 system-ui, sans-serif }
main { max-width: 860px; margin: auto; padding: 2.5rem 1rem; overflow-wrap: anywhere }
header, .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .6rem }
header { align-items: center; margin-bottom: 1.6rem; color: #375064 }
section { padding: 1.6rem; background: white; border: 1px solid #d7e1e8; border-radius: 10px; margin-bottom: 1rem }
h1 { font-size: clamp(1.45rem, 4vw, 2rem); line-height: 1.2; margin: 1rem 0 }
h2 { font-size: 1.1rem; margin: 0 0 .6rem }
p, ul { margin: .6rem 0 }
ul { padding-left: 1.3rem }
.status { font-weight: 700; background: #e7edf5; color: #314a62; padding: .2rem .65rem; border-radius: 4px }
.PASS, .MATCHED { color: #09644e; background: #def6ec }
.FAIL, .MISSING, .DIGEST_MISMATCH { color: #99281f; background: #ffebe7 }
.NOT_VERIFIED { color: #754200; background: #fff1ce }
code, small { font-size: .85rem }
code, td { white-space: pre-wrap }
table { width: 100%; border-collapse: collapse; table-layout: fixed; margin-top: 1.2rem }
td, th { text-align: left; vertical-align: top; padding: .6rem .4rem; border-bottom: 1px solid #dfe5ea }
th, small { color: #42596e }
th { font-size: .88rem }
summary { cursor: pointer; font-weight: 600 }
@media print { body { background: white } section { break-inside: avoid } }
@media (max-width: 480px) { section { padding: .85rem } table { font-size: .86rem } }
"""


def render_html(report: Report) -> str:
    finding = report.findings[0]  # One check in v1.
    original = finding.evidence.intended
    executed = finding.evidence.executed
    observed = finding.evidence.reported_comparison_description

    def row(label, comparison):
        if isinstance(comparison, FactorContrast) or comparison is original:
            cells = "".join(f"<td>{escape(v)}</td>" for v in
                            (comparison.factor, comparison.numerator, comparison.denominator))
        else:
            form = "Unavailable" if comparison is None else f"Unsupported form ({comparison.form})"
            cells = f'<td colspan="3">{escape(form)}</td>'
        return f'<tr><th scope="row">{label}</th>{cells}</tr>'

    items = "".join(
        f'<div class="row"><code>{escape(c.path)}</code>'
        f'<span class="status {c.status}">{c.status}</span></div>'
        f'<details><summary>SHA-256 · {escape(c.role)}</summary>'
        f'<p>Expected <code>{c.expected_sha256}</code><br>'
        f'Observed <code>{c.actual_sha256 or "Missing"}</code></p></details>'
        for c in report.artifact_verification
    )
    limits = "".join(f"<li>{escape(v)}</li>" for v in finding.limitations)
    coverage = report.coverage if not report.applied_rules else f"{finding.rule_id} · v{finding.rule_version}"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{finding.status} · {finding.rule_id} · SilentFail</title><style>{STYLE}</style></head>
<body><main>
<header><strong>SilentFail &nbsp; / &nbsp; Local audit</strong><small>{escape(report.audit_timestamp)}</small></header>
<section>
<div class="row"><span class="status {finding.status}">{finding.status}</span><code>{coverage}</code></div>
<h1>{escape(finding.title)}</h1>
<code>{finding.reason_code}</code>
<p>{escape(finding.message)}</p>
<table><thead><tr><th scope="col">Source</th><th scope="col">Factor</th>
<th scope="col">Numerator</th><th scope="col">Denominator</th></tr></thead>
<tbody>{row("Declared", original)}{row("Recorded", executed)}</tbody></table>
<p><small>Recorded description</small><br><code>{escape(observed or "Unavailable")}</code></p>
</section>
<section><h2>Artifact verification</h2>{items or "<p>No evidence file supplied.</p>"}</section>
<section><h2>What to do next</h2><p>{escape(finding.remediation)}</p></section>
<section><h2>Limits of this check</h2><ul>{limits}</ul></section>
<details><summary>Audit record</summary>
<p>Declared analysis · {escape(report.analysis_type)} / {escape(report.method)}</p>
<p>Execution · {escape(report.execution_status or "Unavailable")}</p>
<p>Intent SHA-256 · <code>{report.intent_sha256}</code></p>
<p>Evidence SHA-256 · <code>{report.evidence_sha256 or "Missing"}</code></p>
</details>
<p><small>SilentFail {escape(report.engine_version)} · {finding.case_id} · Exit {report.exit_code}</small></p>
</main></body></html>
"""


def _publish(fd, documents, intent_stat, force):
    for name in documents:
        try:
            current = os.stat(name, dir_fd=fd, follow_symlinks=False)
        except FileNotFoundError:
            continue
        if not force:
            raise AuditError(f"{name} exists. Use --force to replace reports")
        if not stat.S_ISREG(current.st_mode) or os.path.samestat(current, intent_stat):
            raise AuditError(f"refusing to replace protected file {name}")

    staged = {}
    try:
        for name, data in documents.items():
            temp = ".silentfail-" + secrets.token_hex(12)
            file = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=fd)
            staged[name] = temp
            with os.fdopen(file, "wb") as stream:
                stream.write(data.encode("utf-8"))
        for name, temp in staged.items():
            if force:
                os.replace(temp, name, src_dir_fd=fd, dst_dir_fd=fd)
            else:
                os.link(temp, name, src_dir_fd=fd, dst_dir_fd=fd)
    finally:
        for temp in staged.values():
            try:
                os.unlink(temp, dir_fd=fd)
            except FileNotFoundError:
                pass


def write_reports(report: Report, out: Path, analysis: Path, intent: Path, force=False):
    root = analysis.resolve(strict=True)
    location = out.absolute()
    if ".." in location.parts or location.resolve().is_relative_to(root):
        raise AuditError("use a separate report directory outside the analysis, without '..'")
    documents = {
        "report.json": report.model_dump_json(indent=2) + "\n",
        "report.html": render_html(report),
    }
    # Do not create parents through symlinks, including dangling ones.
    fd = os.open(location.anchor, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in location.parts[1:]:
            try:
                os.mkdir(part, mode=0o700, dir_fd=fd)
            except FileExistsError:
                pass
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        _publish(fd, documents, intent.stat(), force)
    finally:
        os.close(fd)
