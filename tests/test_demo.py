"""The demo must keep working, because it is our proof that milestone 1 does what it says."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_the_demo_plays_to_the_end() -> None:
    script = Path(__file__).parents[1] / "scripts" / "demo_m1.py"
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, encoding="utf-8", timeout=120
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "The whole story works." in result.stdout
