"""Enforce real integration coverage even with -k, -m, or a missing dependency."""
import os

import pytest

REQUIRED = os.environ.get("SILENTFAIL_REQUIRE_INTEGRATION") == "1"
EXPECTED = 1
passed = set()
omitted = set()


def pytest_deselected(items):
    if REQUIRED:
        omitted.update(i.nodeid for i in items if i.get_closest_marker("integration"))


def pytest_runtest_logreport(report):
    if REQUIRED and "integration" in report.keywords:
        if report.skipped:
            omitted.add(report.nodeid)
        elif report.when == "call" and report.passed:
            passed.add(report.nodeid)


def pytest_sessionfinish(session, exitstatus):
    if REQUIRED and (omitted or len(passed) < EXPECTED):
        reporter = session.config.pluginmanager.get_plugin("terminalreporter")
        if reporter:
            reporter.write_line(
                f"Required integration coverage failed. Passed {len(passed)} of at least "
                f"{EXPECTED}. Skipped or deselected {sorted(omitted)}."
            )
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
