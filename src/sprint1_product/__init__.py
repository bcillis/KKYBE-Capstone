"""
Kafka Remote Storage Plugin Testing Framework

A comprehensive testing framework for evaluating Kafka remote storage plugins
with performance metrics and cost simulation.
"""

__version__ = "0.1.0"

from kafka_remote_tester.core.test_runner import TestRunner
from kafka_remote_tester.core.config import WorkloadConfig

__all__ = ["TestRunner", "WorkloadConfig"]
