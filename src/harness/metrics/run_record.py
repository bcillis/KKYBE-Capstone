"""Structured run record: config + summary stats + pointers to raw time-series."""

import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class RunRecord:
    """
    One structured record per run: config snapshot, summary stats,
    pointers to raw time-series files. Source of truth for run metadata and metrics.
    """

    run_id: str
    experiment_name: str
    repetition: int
    timestamp: str
    config: Dict[str, Any]
    summary_stats: Dict[str, Any]
    raw_series_path: Optional[str] = None
    raw_latency_path: Optional[str] = None
    valid: bool = True
    invalid_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "experiment_name": self.experiment_name,
            "repetition": self.repetition,
            "timestamp": self.timestamp,
            "config": self.config,
            "summary_stats": self.summary_stats,
            "raw_series_path": self.raw_series_path,
            "raw_latency_path": self.raw_latency_path,
            "valid": self.valid,
            "invalid_reason": self.invalid_reason,
        }

    def to_runs_row(self) -> Dict[str, Any]:
        """
        Build one row for the Supabase `runs` table: run_id (UUID), layout_type,
        run_start_time, run_end_time (ISO), and all metrics. Handles UUIDs and timestamps.
        """
        s = self.summary_stats
        run_start = s.get("run_start_time")
        run_end = s.get("run_end_time")
        if isinstance(run_start, (int, float)):
            run_start = datetime.fromtimestamp(run_start, tz=timezone.utc).isoformat()
        if isinstance(run_end, (int, float)):
            run_end = datetime.fromtimestamp(run_end, tz=timezone.utc).isoformat()
        return {
            "run_id": self.run_id,
            "experiment_name": self.experiment_name,
            "repetition": self.repetition,
            "layout_type": s.get("layout_type"),
            "run_start_time": run_start,
            "run_end_time": run_end,
            "total_bytes_produced": s.get("total_bytes_produced"),
            "total_bytes_consumed": s.get("total_bytes_consumed"),
            "message_size_bytes": s.get("message_size_bytes"),
            "messages_sent": s.get("messages_sent"),
            "messages_consumed": s.get("messages_consumed"),
            "producer_count": s.get("producer_count"),
            "consumer_count": s.get("consumer_count"),
            "fetch_latency_p50_ms": s.get("fetch_latency_p50_ms"),
            "fetch_latency_p95_ms": s.get("fetch_latency_p95_ms"),
            "fetch_latency_p99_ms": s.get("fetch_latency_p99_ms"),
            "recovery_latency_ms": s.get("recovery_latency_ms"),
            "producer_throughput_mb_s": s.get("producer_throughput_mb_s"),
            "consumer_throughput_mb_s": s.get("consumer_throughput_mb_s"),
            "valid": self.valid,
            "invalid_reason": self.invalid_reason,
            "notes": s.get("notes"),
        }

    def save(self, output_dir: str) -> str:
        """Save to JSON; return filepath."""
        os.makedirs(output_dir, exist_ok=True)
        path = Path(output_dir) / f"run_{self.run_id}.json"
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)
        logger.info("Run record saved to %s", path)
        return str(path)


def compute_latency_summary(latencies_ms: List[float], percentiles: List[int] = None) -> Dict[str, Any]:
    """Compute p50, p95, p99 from raw latency samples."""
    if percentiles is None:
        percentiles = [50, 95, 99]
    if not latencies_ms:
        return {"count": 0}

    sorted_vals = sorted(latencies_ms)
    n = len(sorted_vals)
    result = {
        "count": n,
        "mean": sum(sorted_vals) / n,
        "min": sorted_vals[0],
        "max": sorted_vals[-1],
    }
    for p in percentiles:
        idx = int(n * p / 100)
        idx = min(idx, n - 1)
        result[f"p{p}"] = sorted_vals[idx]
    return result


def aggregate_runs(records: List[RunRecord]) -> Dict[str, Any]:
    """Aggregate across repetitions: mean/std of summary stats."""
    if not records:
        return {}

    valid_records = [r for r in records if r.valid]
    if not valid_records:
        return {"valid_count": 0, "invalid_count": len(records)}

    # Collect numeric stats
    stats_keys = set()
    for r in valid_records:
        for k, v in r.summary_stats.items():
            if isinstance(v, (int, float)):
                stats_keys.add(k)

    agg = {
        "valid_count": len(valid_records),
        "invalid_count": len(records) - len(valid_records),
        "repetitions": len(records),
    }

    for key in stats_keys:
        values = []
        for r in valid_records:
            v = r.summary_stats.get(key)
            if isinstance(v, (int, float)):
                values.append(v)
        if values:
            mean_val = sum(values) / len(values)
            variance = sum((x - mean_val) ** 2 for x in values) / len(values)
            std_val = variance ** 0.5
            agg[f"{key}_mean"] = mean_val
            agg[f"{key}_std"] = std_val

    return agg
