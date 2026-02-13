"""Experiment schema - Source of Truth for run parameters."""

from dataclasses import dataclass, field, fields
from typing import Any, Dict, List, Optional
import json
import yaml

VALID_RESET_POLICIES = frozenset({"none", "topic_recreate", "full_reset"})


@dataclass
class WorkloadParams:
    """Fixed workload parameters for repeatable experiments."""

    message_size: int = 1024
    message_count: int = 100_000
    partition_count: int = 6
    replication_factor: int = 2
    producer_count: int = 4
    consumer_count: int = 2
    messages_per_second: int = 500
    # Kafka topic config for retention (bytes) - used for cold-read phase
    log_retention_bytes: int = 100 * 1024 * 1024  # 100 MB default


@dataclass
class ExperimentSpec:
    """
    Canonical experiment definition.
    Schema supports YAML/JSON with plugin_type, chunk_size, workload_params,
    repetitions, and reset_policy.
    """

    name: str = "experiment"
    plugin_type: str = "mock"
    chunk_size_mb: Optional[int] = None
    workload_params: WorkloadParams = field(default_factory=WorkloadParams)
    repetitions: int = 1
    reset_policy: str = "none"

    # Layout / storage layout type (e.g. "baseline", "manifest_chunked", "range_fetch") for run metadata
    layout_type: Optional[str] = None
    # Optional notes per experiment (stored in runs row)
    notes: Optional[str] = None

    # Kafka cluster connection
    bootstrap_servers: List[str] = field(default_factory=lambda: ["localhost:9092"])
    topic: str = "harness-experiment-topic"

    # Throughput guardrail: expected MB/s (from spec); deviation threshold (e.g. 0.2 = 20%)
    expected_throughput_mb_s: Optional[float] = None
    throughput_deviation_threshold: float = 0.2

    # JMX scrape for guardrail (optional)
    jmx_host: Optional[str] = None
    jmx_port: int = 9999

    def __post_init__(self):
        if self.reset_policy not in VALID_RESET_POLICIES:
            raise ValueError(
                f"Invalid reset_policy: '{self.reset_policy}'. "
                f"Must be one of: {sorted(VALID_RESET_POLICIES)}"
            )
        if self.repetitions < 1:
            raise ValueError("repetitions must be >= 1")

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExperimentSpec":
        """Parse from dictionary (YAML/JSON loaded)."""
        workload = data.get("workload_params", {})
        valid_keys = {f.name for f in fields(WorkloadParams)}
        if isinstance(workload, dict):
            filtered = {k: v for k, v in workload.items() if k in valid_keys}
            wp = WorkloadParams(**filtered)
        else:
            wp = WorkloadParams()

        return cls(
            name=data.get("name", "experiment"),
            plugin_type=data.get("plugin_type", "mock"),
            chunk_size_mb=data.get("chunk_size_mb"),
            workload_params=wp,
            repetitions=int(data.get("repetitions", 1)),
            reset_policy=data.get("reset_policy", "none"),
            layout_type=data.get("layout_type"),
            notes=data.get("notes"),
            bootstrap_servers=data.get("bootstrap_servers", ["localhost:9092"]),
            topic=data.get("topic", "harness-experiment-topic"),
            expected_throughput_mb_s=data.get("expected_throughput_mb_s"),
            throughput_deviation_threshold=float(data.get("throughput_deviation_threshold", 0.2)),
            jmx_host=data.get("jmx_host"),
            jmx_port=int(data.get("jmx_port", 9999)),
        )

    @classmethod
    def from_yaml(cls, path: str) -> "ExperimentSpec":
        """Load from YAML file."""
        with open(path, "r") as f:
            data = yaml.safe_load(f) or {}
        # Support top-level experiment block or flat structure
        if "experiment" in data:
            data = {**data.get("experiment", {}), **{k: v for k, v in data.items() if k != "experiment"}}
        return cls.from_dict(data)

    @classmethod
    def from_json(cls, path: str) -> "ExperimentSpec":
        """Load from JSON file."""
        with open(path, "r") as f:
            data = json.load(f) or {}
        if "experiment" in data:
            data = {**data.get("experiment", {}), **{k: v for k, v in data.items() if k != "experiment"}}
        return cls.from_dict(data)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for output/aggregation."""
        return {
            "name": self.name,
            "plugin_type": self.plugin_type,
            "chunk_size_mb": self.chunk_size_mb,
            "workload_params": {
                "message_size": self.workload_params.message_size,
                "message_count": self.workload_params.message_count,
                "partition_count": self.workload_params.partition_count,
                "replication_factor": self.workload_params.replication_factor,
                "producer_count": self.workload_params.producer_count,
                "consumer_count": self.workload_params.consumer_count,
                "messages_per_second": self.workload_params.messages_per_second,
                "log_retention_bytes": self.workload_params.log_retention_bytes,
            },
            "repetitions": self.repetitions,
            "reset_policy": self.reset_policy,
            "layout_type": self.layout_type,
            "notes": self.notes,
            "bootstrap_servers": self.bootstrap_servers,
            "topic": self.topic,
        }
