"""Main test runner for executing workload tests."""

import time
import logging
import json
import os
from typing import List, Dict, Any, Optional
from datetime import datetime

from kafka_remote_tester.core.config import WorkloadConfig, TestConfig
from kafka_remote_tester.metrics.collector import MetricsCollector
from kafka_remote_tester.metrics.cost_calculator import CostCalculator
from kafka_remote_tester.workloads.producer import (
    SequentialProducer, RandomProducer, TransactionalProducer
)
from kafka_remote_tester.workloads.consumer import WorkloadConsumer, SeekingConsumer

logger = logging.getLogger(__name__)


class TestResults:
    """Container for test results."""
    
    def __init__(self, test_name: str, config: WorkloadConfig, 
                 metrics_summary: Dict[str, Any], cost_breakdown: Dict[str, Any],
                 producer_stats: List[Dict], consumer_stats: List[Dict]):
        self.test_name = test_name
        self.config = config
        self.metrics_summary = metrics_summary
        self.cost_breakdown = cost_breakdown
        self.producer_stats = producer_stats
        self.consumer_stats = consumer_stats
        self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert results to dictionary."""
        return {
            'test_name': self.test_name,
            'timestamp': self.timestamp,
            'config': {
                'duration': self.config.duration,
                'producer_count': self.config.producer_count,
                'consumer_count': self.config.consumer_count,
                'message_size': self.config.message_size,
                'messages_per_second': self.config.messages_per_second,
                'workload_type': self.config.workload_type,
                'enable_transactions': self.config.enable_transactions,
            },
            'metrics': self.metrics_summary,
            'cost': self.cost_breakdown,
            'producers': self.producer_stats,
            'consumers': self.consumer_stats,
        }
    
    def save_to_file(self, output_dir: str):
        """Save results to JSON file."""
        os.makedirs(output_dir, exist_ok=True)
        
        # Create timestamped filename
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.test_name}_{timestamp_str}.json"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
        
        logger.info(f"Results saved to {filepath}")
        return filepath
    
    def print_summary(self):
        """Print human-readable summary."""
        print("\n" + "="*80)
        print(f"TEST RESULTS: {self.test_name}")
        print("="*80)
        print(f"Timestamp: {self.timestamp}")
        print(f"Duration: {self.config.duration}s")
        print(f"Workload Type: {self.config.workload_type}")
        print()
        
        # Latency metrics
        print("LATENCY METRICS")
        print("-" * 80)
        for operation, stats in self.metrics_summary.get('latency', {}).items():
            if stats:
                print(f"\n{operation.upper()}:")
                print(f"  Count: {stats.get('count', 0)}")
                print(f"  Mean: {stats.get('mean', 0):.2f} ms")
                print(f"  Median: {stats.get('median', 0):.2f} ms")
                print(f"  P95: {stats.get('p95', 0):.2f} ms")
                print(f"  P99: {stats.get('p99', 0):.2f} ms")
        
        # Throughput metrics
        print("\n\nTHROUGHPUT METRICS")
        print("-" * 80)
        for operation, stats in self.metrics_summary.get('throughput', {}).items():
            if stats:
                print(f"\n{operation.upper()}:")
                print(f"  Total Operations: {stats.get('total_operations', 0)}")
                print(f"  Total Bytes: {stats.get('total_bytes', 0):,}")
                print(f"  Ops/sec: {stats.get('avg_ops_per_second', 0):.2f}")
                print(f"  MB/sec: {stats.get('avg_mb_per_second', 0):.2f}")
        
        # Remote storage metrics
        print("\n\nREMOTE STORAGE METRICS")
        print("-" * 80)
        remote = self.metrics_summary.get('remote_storage', {})
        print(f"Segment Copies: {remote.get('segment_copies', 0)}")
        print(f"Segment Fetches: {remote.get('segment_fetches', 0)}")
        print(f"Segment Deletes: {remote.get('segment_deletes', 0)}")
        print(f"Cache Hits: {remote.get('cache_hits', 0)}")
        print(f"Cache Misses: {remote.get('cache_misses', 0)}")
        print(f"Cache Hit Rate: {remote.get('cache_hit_rate_percent', 0):.2f}%")
        
        # Cost breakdown
        print("\n\nCOST BREAKDOWN")
        print("-" * 80)
        print(f"Storage Cost: ${self.cost_breakdown.get('storage_cost', 0):.4f}")
        print(f"PUT Request Cost: ${self.cost_breakdown.get('put_request_cost', 0):.4f}")
        print(f"GET Request Cost: ${self.cost_breakdown.get('get_request_cost', 0):.4f}")
        print(f"LIST Request Cost: ${self.cost_breakdown.get('list_request_cost', 0):.4f}")
        print(f"Data Transfer Cost: ${self.cost_breakdown.get('data_transfer_cost', 0):.4f}")
        print(f"TOTAL COST: ${self.cost_breakdown.get('total_cost', 0):.4f}")
        
        # Projected monthly cost
        if 'monthly_projection' in self.cost_breakdown:
            monthly = self.cost_breakdown['monthly_projection']
            print(f"\nProjected Monthly Cost: ${monthly.get('total_cost', 0):.2f}")
        
        print("\n" + "="*80 + "\n")


class TestRunner:
    """Main test runner for executing workload tests."""
    
    def __init__(self, config: WorkloadConfig, test_name: str = "kafka_test",
                 output_dir: str = "results"):
        """
        Initialize test runner.
        
        Args:
            config: Workload configuration
            test_name: Name for this test
            output_dir: Directory for output files
        """
        self.config = config
        self.test_name = test_name
        self.output_dir = output_dir
        
        # Initialize components
        self.metrics_collector = MetricsCollector(collection_interval=5)
        self.cost_calculator = CostCalculator(cloud_provider="azure")
        
        self.producers: List = []
        self.consumers: List = []
    
    @classmethod
    def from_yaml(cls, yaml_file: str) -> 'TestRunner':
        """Create test runner from YAML configuration."""
        test_config = TestConfig.from_yaml(yaml_file)
        return cls(
            config=test_config.workload,
            test_name=test_config.test_name,
            output_dir=test_config.output_dir
        )
    
    def _create_producers(self):
        """Create producer instances based on configuration."""
        producer_class = SequentialProducer
        
        if self.config.workload_type == "random":
            producer_class = RandomProducer
        elif self.config.workload_type == "transactional":
            producer_class = TransactionalProducer
        
        for i in range(self.config.producer_count):
            # Distribute messages per second across producers, ensuring at least 1
            msgs_per_sec = max(1, self.config.messages_per_second // self.config.producer_count)
            
            producer = producer_class(
                bootstrap_servers=self.config.bootstrap_servers,
                topic=self.config.topic,
                message_size=self.config.message_size,
                messages_per_second=msgs_per_sec,
                duration=self.config.duration,
                producer_id=i,
                metrics_callback=self.metrics_collector.record_latency
            )
            
            if isinstance(producer, TransactionalProducer):
                producer.transaction_size = self.config.transaction_size
            
            self.producers.append(producer)
    
    def _create_consumers(self):
        """Create consumer instances based on configuration."""
        consumer_class = WorkloadConsumer
        
        if self.config.workload_type in ["random", "mixed"]:
            consumer_class = SeekingConsumer
        
        for i in range(self.config.consumer_count):
            consumer = consumer_class(
                bootstrap_servers=self.config.bootstrap_servers,
                topic=self.config.topic,
                consumer_id=i,
                metrics_callback=self.metrics_collector.record_latency
            )
            self.consumers.append(consumer)
    
    def run(self) -> TestResults:
        """
        Run the test workload.
        
        Returns:
            TestResults object with all metrics and analysis
        """
        logger.info(f"Starting test: {self.test_name}")
        logger.info(f"Configuration: {self.config}")
        
        # Create workload components
        self._create_producers()
        self._create_consumers()
        
        # Start metrics collection
        self.metrics_collector.start()
        
        try:
            # Start producers
            logger.info(f"Starting {len(self.producers)} producers...")
            for producer in self.producers:
                producer.start()
            
            # Small delay to let producers start
            time.sleep(2)
            
            # Start consumers
            logger.info(f"Starting {len(self.consumers)} consumers...")
            for consumer in self.consumers:
                consumer.start(duration=self.config.duration)
            
            # Wait for test duration
            logger.info(f"Running test for {self.config.duration} seconds...")
            
            # Monitor progress
            start_time = time.time()
            while time.time() - start_time < self.config.duration:
                elapsed = int(time.time() - start_time)
                remaining = self.config.duration - elapsed
                
                if elapsed % 30 == 0:  # Log every 30 seconds
                    logger.info(f"Test progress: {elapsed}s elapsed, {remaining}s remaining")
                
                time.sleep(1)
            
            logger.info("Test duration completed, stopping workloads...")
            
        finally:
            # Stop all producers and consumers
            for producer in self.producers:
                producer.stop()
            
            for consumer in self.consumers:
                consumer.stop()
            
            # Stop metrics collection
            self.metrics_collector.stop()
        
        # Collect results
        logger.info("Collecting results...")
        
        metrics_summary = self.metrics_collector.get_summary()
        
        # Calculate costs
        cost_breakdown = self.cost_calculator.estimate_from_metrics(
            metrics_summary, self.config.duration
        )
        
        # Project monthly costs
        monthly_cost = self.cost_calculator.project_monthly_cost(
            cost_breakdown, self.config.duration
        )
        
        # Combine cost breakdowns
        cost_dict = cost_breakdown.to_dict()
        cost_dict['monthly_projection'] = monthly_cost.to_dict()
        
        # Gather producer and consumer stats
        producer_stats = [p.get_stats() for p in self.producers]
        consumer_stats = [c.get_stats() for c in self.consumers]
        
        # Create results object
        results = TestResults(
            test_name=self.test_name,
            config=self.config,
            metrics_summary=metrics_summary,
            cost_breakdown=cost_dict,
            producer_stats=producer_stats,
            consumer_stats=consumer_stats
        )
        
        # Save and display results
        results.save_to_file(self.output_dir)
        results.print_summary()
        
        return results
