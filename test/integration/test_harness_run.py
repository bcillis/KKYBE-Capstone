"""
Integration tests for harness: one full run with mocked workload so no Kafka is required.
Verifies experiment spec loading, controller flow, RunRecord structure, and required metrics.
"""

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from prototype.controller import HarnessController, _NoOpLifecycle
from prototype.metrics.run_record import RunRecord
from prototype.models.experiment_spec import ExperimentSpec


@pytest.fixture
def minimal_spec_dict():
    """Minimal experiment spec for testing (no Kafka needed when workload is mocked)."""
    return {
        "name": "integration-test",
        "plugin_type": "mock",
        "repetitions": 1,
        "reset_policy": "none",
        "layout_type": "baseline",
        "notes": "integration test run",
        "bootstrap_servers": ["localhost:9092"],
        "topic": "test-topic",
        "workload_params": {
            "message_size": 512,
            "message_count": 100,
            "partition_count": 2,
            "replication_factor": 1,
            "producer_count": 2,
            "consumer_count": 1,
            "messages_per_second": 50,
            "log_retention_bytes": 10 * 1024 * 1024,
        },
    }


@pytest.fixture
def spec(minimal_spec_dict):
    return ExperimentSpec.from_dict(minimal_spec_dict)


def test_spec_from_dict_has_layout_and_notes(minimal_spec_dict):
    s = ExperimentSpec.from_dict(minimal_spec_dict)
    assert s.layout_type == "baseline"
    assert s.notes == "integration test run"
    assert s.workload_params.message_size == 512
    assert s.workload_params.producer_count == 2
    assert s.workload_params.consumer_count == 1


def test_spec_from_yaml_loads_harness_config():
    """Load real harness experiment YAML; ensure spec has workload and optional layout/notes."""
    config_path = Path(__file__).resolve().parents[2] / "config" / "harness_experiment.yaml"
    if not config_path.exists():
        pytest.skip("config/harness_experiment.yaml not found")
    spec = ExperimentSpec.from_yaml(str(config_path))
    assert spec.name
    assert spec.workload_params.message_size > 0
    assert spec.workload_params.message_count > 0
    assert spec.workload_params.producer_count >= 1
    assert spec.workload_params.consumer_count >= 1
    assert spec.bootstrap_servers
    assert spec.topic
    # layout_type/notes optional; to_dict should include them
    d = spec.to_dict()
    assert "layout_type" in d
    assert "workload_params" in d
    assert d["workload_params"]["message_size"] == spec.workload_params.message_size


def test_noop_lifecycle_does_not_raise():
    noop = _NoOpLifecycle()
    noop.start()
    assert noop.is_healthy() is True
    noop.clean_reset()
    noop.stop()


@patch("prototype.experiment_runner.WorkloadEngine")
@patch("prototype.experiment_runner.ColdReadManager")
@patch("prototype.experiment_runner.scrape_broker_throughput")
def test_run_single_produces_record_with_all_required_metrics(
    mock_jmx,
    mock_cold_manager_cls,
    mock_engine_cls,
    spec,
):
    """One run (mocked workload, no cold read) produces a RunRecord with all harness metrics."""
    mock_jmx.return_value = {
        "producer_throughput_mb_s": 0.5,
        "consumer_throughput_mb_s": 0.3,
    }
    mock_engine = MagicMock()
    mock_engine.produce_until_count.return_value = {"messages_sent": 100, "bytes_sent": 51200}
    mock_engine.messages_sent = 100
    mock_engine.produce_errors = 0
    mock_engine_cls.return_value = mock_engine

    from prototype.experiment_runner import ExperimentRunner

    runner = ExperimentRunner(
        spec=spec,
        lifecycle=_NoOpLifecycle(),
        output_dir=tempfile.mkdtemp(),
        run_cold_read=False,
        run_recovery=False,
        database_client=MagicMock(),
    )
    record = runner.run_single(repetition=0)

    assert isinstance(record, RunRecord)
    assert record.valid is True
    assert record.run_id is not None
    assert len(record.run_id) >= 8  # UUID string

    s = record.summary_stats
    # Workload ground truth
    assert s.get("messages_sent") == 100
    assert s.get("bytes_produced") == 51200
    assert s.get("total_bytes_produced") == 51200
    assert s.get("message_size_bytes") == 512
    assert s.get("producer_count") == 2
    assert s.get("consumer_count") == 1
    # Run metadata
    assert s.get("layout_type") == "baseline"
    assert s.get("run_start_time") is not None
    assert s.get("run_end_time") is not None
    # JMX guardrails
    assert "producer_throughput_mb_s" in s
    assert "consumer_throughput_mb_s" in s
    # Fetch latency percentiles (from produce-only run we may have no fetch samples; still keys present)
    assert "fetch_latency_p50_ms" in s or "fetch_latency" in s
    assert "recovery_latency_ms" in s or "recovery_latency_ms" is None  # not run

    row = record.to_runs_row()
    assert row["run_id"] == record.run_id
    assert row["experiment_name"] == spec.name
    assert row["layout_type"] == "baseline"
    assert row["messages_sent"] == 100
    assert row["message_size_bytes"] == 512
    assert row["producer_count"] == 2
    assert row["consumer_count"] == 1
    assert row["notes"] == "integration test run"
    assert "run_start_time" in row
    assert "run_end_time" in row


@patch("prototype.experiment_runner.WorkloadEngine")
@patch("prototype.experiment_runner.ColdReadManager")
@patch("prototype.experiment_runner.scrape_broker_throughput")
def test_controller_run_writes_aggregate(
    mock_jmx,
    mock_cold_manager_cls,
    mock_engine_cls,
    spec,
):
    """Controller run (mocked) writes aggregate.json and returns list of RunRecords."""
    mock_jmx.return_value = {"producer_throughput_mb_s": None, "consumer_throughput_mb_s": None}
    mock_engine = MagicMock()
    mock_engine.produce_until_count.return_value = {"messages_sent": 10, "bytes_sent": 5120}
    mock_engine.messages_sent = 10
    mock_engine.produce_errors = 0
    mock_engine_cls.return_value = mock_engine

    with tempfile.TemporaryDirectory() as out:
        controller = HarnessController(
            spec=spec,
            lifecycle=_NoOpLifecycle(),
            output_dir=out,
            run_cold_read=False,
            run_recovery=False,
        )
        records = controller.run()
        assert len(records) == 1
        agg_path = Path(out) / "aggregate.json"
        assert agg_path.exists()
        agg = json.loads(agg_path.read_text())
        assert "valid_count" in agg
        assert agg["valid_count"] == 1
        assert "repetitions" in agg
