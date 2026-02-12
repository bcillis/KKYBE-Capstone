"""HarnessController: orchestrates repeatable experiments with lifecycle and aggregation."""

import json
import logging
from pathlib import Path
from typing import List, Optional

from prototype.experiment_runner import ExperimentRunner
from prototype.lifecycle.base import ClusterLifecycle
from prototype.lifecycle.docker_manager import DockerComposeLifecycle
from prototype.metrics.run_record import RunRecord, aggregate_runs
from prototype.models.experiment_spec import ExperimentSpec

logger = logging.getLogger(__name__)


class HarnessController:
    """
    Central controller: Source of Truth for experiment parameters.
    Manages cluster lifecycle, repetitions, clean reset, and result aggregation.
    """

    def __init__(
        self,
        spec: ExperimentSpec,
        lifecycle: Optional[ClusterLifecycle] = None,
        compose_path: Optional[str] = None,
        output_dir: str = "harness_results",
        run_cold_read: bool = True,
        run_recovery: bool = False,
    ):
        self.spec = spec
        self.output_dir = output_dir
        self.run_cold_read = run_cold_read
        self.run_recovery = run_recovery

        if lifecycle is not None:
            self.lifecycle = lifecycle
        elif compose_path:
            self.lifecycle = DockerComposeLifecycle(compose_path=compose_path)
        else:
            self.lifecycle = None  # No cluster management; assume external cluster

    def run(self) -> List[RunRecord]:
        """
        Execute full experiment: start cluster, run repetitions with reset,
        aggregate results.
        """
        records: List[RunRecord] = []

        if self.lifecycle is not None:
            self.lifecycle.start()

        try:
            for rep in range(self.spec.repetitions):
                logger.info("Repetition %d/%d", rep + 1, self.spec.repetitions)

                if (
                    rep > 0
                    and self.spec.reset_policy in ("topic_recreate", "full_reset")
                    and self.lifecycle
                ):
                    logger.info("Clean reset (policy=%s)", self.spec.reset_policy)
                    self.lifecycle.clean_reset()

                runner = ExperimentRunner(
                    spec=self.spec,
                    lifecycle=self.lifecycle if self.lifecycle is not None else _NoOpLifecycle(),
                    output_dir=self.output_dir,
                    run_cold_read=self.run_cold_read,
                    run_recovery=self.run_recovery,
                )
                record = runner.run_single(repetition=rep)
                records.append(record)

            # Aggregate
            agg = aggregate_runs(records)
            agg_path = Path(self.output_dir) / "aggregate.json"
            Path(self.output_dir).mkdir(parents=True, exist_ok=True)
            with open(agg_path, "w") as f:
                json.dump(agg, f, indent=2)
            logger.info("Aggregate saved to %s", agg_path)

        finally:
            if self.lifecycle is not None:
                self.lifecycle.stop()

        return records


class _NoOpLifecycle(ClusterLifecycle):
    """No-op lifecycle when cluster is managed externally."""

    def start(self) -> None:
        pass

    def stop(self) -> None:
        pass

    def clean_reset(self) -> None:
        pass

    def is_healthy(self) -> bool:
        return True

    def stop_broker(self, broker_id: Optional[int] = None) -> None:
        raise NotImplementedError("No cluster lifecycle configured")

    def start_broker(self, broker_id: Optional[int] = None) -> None:
        raise NotImplementedError("No cluster lifecycle configured")
