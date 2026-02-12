"""Docker Compose lifecycle management with volume wipe for clean reset."""

import logging
import os
import subprocess
import time
from pathlib import Path
from typing import List, Optional

from prototype.lifecycle.base import ClusterLifecycle

logger = logging.getLogger(__name__)


class DockerComposeLifecycle(ClusterLifecycle):
    """
    Manages Kafka cluster via docker-compose.
    Supports clean reset by down -v and up.
    """

    def __init__(
        self,
        compose_path: str,
        compose_project: Optional[str] = None,
        compose_files: Optional[List[str]] = None,
    ):
        """
        Args:
            compose_path: Directory containing docker-compose.yml
            compose_project: Project name for compose (default: directory name)
            compose_files: Additional compose files to merge (e.g. override)
        """
        self.compose_path = Path(compose_path).resolve()
        self.compose_project = compose_project or self.compose_path.name
        self.compose_files = compose_files or []
        self._compose_cmd = ["docker", "compose"]
        if self.compose_files:
            for f in self.compose_files:
                self._compose_cmd.extend(["-f", str(self.compose_path / f)])
        else:
            self._compose_cmd.extend(["-f", str(self.compose_path / "docker-compose.yml")])
        self._compose_cmd.extend(["-p", self.compose_project])

    def _run(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        """Run docker compose command."""
        cmd = self._compose_cmd + list(args)
        logger.debug("Running: %s", " ".join(cmd))
        return subprocess.run(
            cmd,
            cwd=str(self.compose_path),
            capture_output=True,
            text=True,
            check=check,
        )

    def start(self) -> None:
        """Start cluster with docker compose up -d."""
        logger.info("Starting cluster via docker compose...")
        self._run("up", "-d")
        self._wait_healthy(timeout=120)

    def stop(self) -> None:
        """Stop cluster."""
        logger.info("Stopping cluster...")
        self._run("down", check=False)

    def clean_reset(self) -> None:
        """
        Wipe volumes: docker compose down -v, then up -d.
        Ensures fresh state between repetitions.
        """
        logger.info("Clean reset: stopping and removing volumes...")
        self._run("down", "-v", check=False)
        time.sleep(2)  # Allow resources to release
        logger.info("Clean reset: starting fresh cluster...")
        self._run("up", "-d")
        self._wait_healthy(timeout=120)

    def is_healthy(self) -> bool:
        """Check if Kafka brokers are up via bootstrap connectivity."""
        try:
            from kafka import KafkaConsumer
            # Force 127.0.0.1 and a very short timeout for the check
            consumer = KafkaConsumer(
                bootstrap_servers=["127.0.0.1:9092"],
                request_timeout_ms=1000,
                connections_max_idle_ms=1000,
            )
            # Try to fetch metadata
            topics = consumer.topics()
            consumer.close()
            if topics is not None:
                return True
            return False
        except Exception as e:
            # THIS LINE IS KEY: It will show us the error in the console
            logger.info(f"DEBUG: Health check still waiting... Reason: {e}")
            return False

    def _wait_healthy(self, timeout: int = 60) -> None:
        """Poll until cluster is healthy or timeout."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.is_healthy():
                logger.info("Cluster is healthy")
                return
            time.sleep(2)
        raise RuntimeError(f"Cluster did not become healthy within {timeout}s")

    def stop_broker(self, broker_id: Optional[int] = None) -> None:
        """Stop a broker container. broker_id 0 = kafka-1, etc."""
        svc = f"kafka-{broker_id + 1}" if broker_id is not None else "kafka-1"
        logger.info("Stopping broker: %s", svc)
        self._run("stop", svc)

    def start_broker(self, broker_id: Optional[int] = None) -> None:
        """Start a broker container."""
        svc = f"kafka-{broker_id + 1}" if broker_id is not None else "kafka-1"
        logger.info("Starting broker: %s", svc)
        self._run("start", svc)
