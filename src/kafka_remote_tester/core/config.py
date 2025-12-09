"""Configuration management for the testing framework."""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import yaml


@dataclass
class KafkaConfig:
    """Kafka cluster configuration."""
    bootstrap_servers: List[str]
    topic: str
    partitions: int = 3
    replication_factor: int = 1
    topic_config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RemoteStorageConfig:
    """Remote storage plugin configuration."""
    plugin_type: str  # azure, s3, gcs, custom
    connection: Dict[str, Any] = field(default_factory=dict)
    cache_enabled: bool = True
    cache_size_mb: int = 1024


@dataclass
class WorkloadConfig:
    """Workload configuration for testing."""
    duration: int = 300  # seconds
    producer_count: int = 1
    consumer_count: int = 1
    message_size: int = 1024  # bytes
    messages_per_second: int = 100
    workload_type: str = "sequential"  # sequential, random, transactional, mixed
    key_distribution: str = "uniform"  # uniform, zipfian, sequential
    
    # Additional options
    bootstrap_servers: List[str] = field(default_factory=lambda: ["localhost:9092"])
    topic: str = "test-topic"
    
    # Transactional settings
    enable_transactions: bool = False
    transaction_size: int = 100  # messages per transaction


@dataclass
class MetricsConfig:
    """Metrics collection configuration."""
    collection_interval: int = 5  # seconds
    percentiles: List[int] = field(default_factory=lambda: [50, 95, 99])
    enable_prometheus: bool = False
    prometheus_port: int = 8000


@dataclass
class CostSimulationConfig:
    """Cloud cost simulation configuration."""
    cloud_provider: str = "azure"  # azure, aws, gcp
    region: str = "us-east-1"
    
    # Pricing (can be overridden)
    storage_cost_per_gb_month: Optional[float] = None  # Will use defaults if None
    put_request_cost: Optional[float] = None
    get_request_cost: Optional[float] = None
    list_request_cost: Optional[float] = None
    data_transfer_cost_per_gb: Optional[float] = None


@dataclass
class TestConfig:
    """Complete test configuration."""
    kafka: KafkaConfig
    remote_storage: RemoteStorageConfig
    workload: WorkloadConfig
    metrics: MetricsConfig
    cost_simulation: CostSimulationConfig
    
    output_dir: str = "results"
    test_name: str = "kafka_remote_storage_test"
    
    @classmethod
    def from_yaml(cls, yaml_file: str) -> 'TestConfig':
        """Load configuration from YAML file."""
        with open(yaml_file, 'r') as f:
            data = yaml.safe_load(f)
        
        return cls(
            kafka=KafkaConfig(**data.get('kafka', {})),
            remote_storage=RemoteStorageConfig(**data.get('remote_storage', {})),
            workload=WorkloadConfig(**data.get('workload', {})),
            metrics=MetricsConfig(**data.get('metrics', {})),
            cost_simulation=CostSimulationConfig(**data.get('cost_simulation', {})),
            output_dir=data.get('output_dir', 'results'),
            test_name=data.get('test_name', 'kafka_remote_storage_test')
        )
    
    def to_yaml(self, yaml_file: str):
        """Save configuration to YAML file."""
        data = {
            'kafka': {
                'bootstrap_servers': self.kafka.bootstrap_servers,
                'topic': self.kafka.topic,
                'partitions': self.kafka.partitions,
                'replication_factor': self.kafka.replication_factor,
                'topic_config': self.kafka.topic_config
            },
            'remote_storage': {
                'plugin_type': self.remote_storage.plugin_type,
                'connection': self.remote_storage.connection,
                'cache_enabled': self.remote_storage.cache_enabled,
                'cache_size_mb': self.remote_storage.cache_size_mb
            },
            'workload': {
                'duration': self.workload.duration,
                'producer_count': self.workload.producer_count,
                'consumer_count': self.workload.consumer_count,
                'message_size': self.workload.message_size,
                'messages_per_second': self.workload.messages_per_second,
                'workload_type': self.workload.workload_type,
                'key_distribution': self.workload.key_distribution,
                'enable_transactions': self.workload.enable_transactions,
                'transaction_size': self.workload.transaction_size
            },
            'metrics': {
                'collection_interval': self.metrics.collection_interval,
                'percentiles': self.metrics.percentiles,
                'enable_prometheus': self.metrics.enable_prometheus,
                'prometheus_port': self.metrics.prometheus_port
            },
            'cost_simulation': {
                'cloud_provider': self.cost_simulation.cloud_provider,
                'region': self.cost_simulation.region
            },
            'output_dir': self.output_dir,
            'test_name': self.test_name
        }
        
        with open(yaml_file, 'w') as f:
            yaml.dump(data, f, default_flow_style=False)
