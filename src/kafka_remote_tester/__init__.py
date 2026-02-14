"""Compatibility shim for the renamed sprint1 product package.

This keeps imports like `kafka_remote_tester.core.config` working by pointing
the old package name at `sprint1_product`.
"""

from pathlib import Path

_legacy_root = Path(__file__).resolve().parents[1] / "sprint1_product"
__path__ = [str(_legacy_root)]

from .core.test_runner import TestRunner  # noqa: E402
from .core.config import WorkloadConfig  # noqa: E402

__all__ = ["TestRunner", "WorkloadConfig"]
