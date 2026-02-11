"""Abstract cluster lifecycle - swap for Remote VMs later."""

from abc import ABC, abstractmethod
from typing import Optional


class ClusterLifecycle(ABC):
    """
    Abstract interface for cluster lifecycle management.
    Implementations: DockerComposeLifecycle (local), RemoteVMLifecycle (future).
    """

    @abstractmethod
    def start(self) -> None:
        """Start the cluster (brokers, etc.)."""
        pass

    @abstractmethod
    def stop(self) -> None:
        """Stop the cluster."""
        pass

    @abstractmethod
    def clean_reset(self) -> None:
        """
        Perform clean reset: wipe volumes, recreate topic/state.
        Used between repetitions when reset_policy requires it.
        """
        pass

    @abstractmethod
    def is_healthy(self) -> bool:
        """Check if cluster is ready to accept traffic."""
        pass

    @abstractmethod
    def stop_broker(self, broker_id: Optional[int] = None) -> None:
        """Stop a specific broker (for recovery phase). None = first/primary."""
        pass

    @abstractmethod
    def start_broker(self, broker_id: Optional[int] = None) -> None:
        """Start a previously stopped broker."""
        pass
