"""Tests for configuration module."""

import pytest
import tempfile
import os
from kafka_remote_tester.core.config import (
    WorkloadConfig, KafkaConfig, RemoteStorageConfig,
    MetricsConfig, CostSimulationConfig, TestConfig
)


def test_workload_config_defaults():
    """Test WorkloadConfig with default values."""
    config = WorkloadConfig()
    
    assert config.duration == 300
    assert config.producer_count == 1
    assert config.consumer_count == 1
    assert config.message_size == 1024
    assert config.messages_per_second == 100
    assert config.workload_type == "sequential"
    assert config.bootstrap_servers == ["localhost:9092"]
    assert config.topic == "test-topic"


def test_workload_config_custom():
    """Test WorkloadConfig with custom values."""
    config = WorkloadConfig(
        duration=600,
        producer_count=5,
        consumer_count=3,
        message_size=2048,
        messages_per_second=1000,
        workload_type="random",
        bootstrap_servers=["broker1:9092", "broker2:9092"],
        topic="custom-topic"
    )
    
    assert config.duration == 600
    assert config.producer_count == 5
    assert config.consumer_count == 3
    assert config.message_size == 2048
    assert config.messages_per_second == 1000
    assert config.workload_type == "random"
    assert len(config.bootstrap_servers) == 2


def test_kafka_config():
    """Test KafkaConfig."""
    config = KafkaConfig(
        bootstrap_servers=["localhost:9092"],
        topic="test-topic",
        partitions=3,
        replication_factor=2
    )
    
    assert config.bootstrap_servers == ["localhost:9092"]
    assert config.topic == "test-topic"
    assert config.partitions == 3
    assert config.replication_factor == 2


def test_remote_storage_config():
    """Test RemoteStorageConfig."""
    config = RemoteStorageConfig(
        plugin_type="azure",
        connection={"account_name": "test"},
        cache_enabled=True,
        cache_size_mb=2048
    )
    
    assert config.plugin_type == "azure"
    assert config.connection["account_name"] == "test"
    assert config.cache_enabled is True
    assert config.cache_size_mb == 2048


def test_metrics_config():
    """Test MetricsConfig."""
    config = MetricsConfig(
        collection_interval=10,
        percentiles=[50, 90, 95, 99],
        enable_prometheus=True,
        prometheus_port=9090
    )
    
    assert config.collection_interval == 10
    assert config.percentiles == [50, 90, 95, 99]
    assert config.enable_prometheus is True
    assert config.prometheus_port == 9090


def test_cost_simulation_config():
    """Test CostSimulationConfig."""
    config = CostSimulationConfig(
        cloud_provider="aws",
        region="us-west-2"
    )
    
    assert config.cloud_provider == "aws"
    assert config.region == "us-west-2"
    assert config.storage_cost_per_gb_month is None  # Should be None by default


def test_test_config_to_yaml():
    """Test saving TestConfig to YAML."""
    kafka_config = KafkaConfig(
        bootstrap_servers=["localhost:9092"],
        topic="test-topic",
        partitions=3
    )
    
    remote_storage_config = RemoteStorageConfig(
        plugin_type="mock"
    )
    
    workload_config = WorkloadConfig(
        duration=60,
        producer_count=2
    )
    
    metrics_config = MetricsConfig()
    cost_config = CostSimulationConfig()
    
    test_config = TestConfig(
        kafka=kafka_config,
        remote_storage=remote_storage_config,
        workload=workload_config,
        metrics=metrics_config,
        cost_simulation=cost_config,
        test_name="test_save"
    )
    
    # Save to temporary file
    with tempfile.TemporaryDirectory() as tmpdir:
        yaml_path = os.path.join(tmpdir, "test_config.yaml")
        test_config.to_yaml(yaml_path)
        
        # Verify file was created
        assert os.path.exists(yaml_path)
        
        # Load it back
        loaded_config = TestConfig.from_yaml(yaml_path)
        
        # Verify key values
        assert loaded_config.kafka.topic == "test-topic"
        assert loaded_config.workload.duration == 60
        assert loaded_config.test_name == "test_save"
