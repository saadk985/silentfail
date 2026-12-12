import yaml

from silentfail.audit import audit
from silentfail.reporting import render_html, write_reports


def test_escape_and_privacy(files):
    intent, bundle, _ = files
    declaration = yaml.safe_load(intent.read_bytes())
    declaration["research_question"]["comparison"]["numerator"] = '<script>"x" & alert(1)</script>'
    intent.write_text(yaml.safe_dump(declaration))
    report = audit(intent, bundle)
    page = render_html(report)
    assert "&lt;script&gt;" in page and "&amp;" in page
    assert "<script" not in page and "default-src 'none'" in page
    assert "http:" not in page and "https:" not in page
    for body in [page, report.model_dump_json()]:
        assert str(bundle.parent) not in body and "simulated result" not in body
        assert "hand edits" in body and "scientific validity" in body


def test_clock(files, monkeypatch):
    intent, bundle, out = files
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "0")
    report = audit(intent, bundle)
    assert report.audit_timestamp == "1970-01-01T00:00:00Z"
    write_reports(report, out, bundle, intent)
    original = [p.read_bytes() for p in sorted(out.iterdir())]
    new = audit(intent, bundle, clock=lambda: "1970-01-01T00:00:00Z")
    write_reports(new, out, bundle, intent, force=True)
    assert [p.read_bytes() for p in sorted(out.iterdir())] == original
