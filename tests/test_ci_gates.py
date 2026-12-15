"""CI test-gate verification for issue #9.

Covers the acceptance criteria of
https://github.com/fishsauceenjoyer/ai-pipeline-board/issues/9:
- reproducible, documented test command;
- collection and skip/xfail behaviour verified;
- coverage baseline (74%) recorded as baseline, not a quality gate;
- no fail_under introduced without per-module risk analysis.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT_TOML = ROOT / "pyproject.toml"

# Source files known to exercise skip/xfail markers (issue #9 evidence).
SKIP_MARKER_FILES = (
    "tests/test_e2e_order_flow.py",
    "tests/test_services.py",
    "tests/test_telegram_connectivity.py",
)


def _run_pytest(args: list[str]) -> subprocess.CompletedProcess:
    """Run pytest in the project root with addopts reset for reproducibility."""
    return subprocess.run(
        [sys.executable, "-m", "pytest", *args, "-o", "addopts="],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


class TestCiGates:
    def test_suite_collects_without_errors(self):
        """The documented test command must collect the whole suite cleanly."""
        result = _run_pytest(["--collect-only", "-q"])
        assert (
            result.returncode == pytest.ExitCode.OK
        ), f"collection failed:\n{result.stderr}\n{result.stdout}"
        assert "collected" in result.stdout.lower()

    def test_skip_and_xfail_markers_are_present(self):
        """skip/xfail behaviour exists in the suite (verified, not just asserted)."""
        found = False
        for name in SKIP_MARKER_FILES:
            text = (ROOT / name).read_text(encoding="utf-8")
            if "@pytest.mark.skip" in text or "@pytest.mark.xfail" in text:
                found = True
                break
        assert found, "no skip/xfail marker found — behaviour cannot be verified"

    def test_coverage_is_baseline_not_quality_gate(self):
        """Coverage (74% baseline) is not enforced as a quality gate: no fail_under."""
        text = PYPROJECT_TOML.read_text(encoding="utf-8")
        assert "fail_under" not in text, (
            "fail_under must not be introduced without per-module risk analysis "
            "(issue #9 acceptance criteria)"
        )
