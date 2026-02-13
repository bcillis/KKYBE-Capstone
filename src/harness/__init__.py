"""Compatibility shim for the moved harness package.

This keeps legacy imports such as `harness.controller` working after the
implementation moved under `prototype/harness`.
"""

from pathlib import Path

_legacy_root = Path(__file__).resolve().parents[1] / "prototype" / "harness"
__path__ = [str(_legacy_root)]

from .controller import HarnessController  # noqa: E402
from .experiment_runner import ExperimentRunner  # noqa: E402

__all__ = ["HarnessController", "ExperimentRunner"]
