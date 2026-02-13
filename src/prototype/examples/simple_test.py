#!/usr/bin/env python3
"""
Simple example of running a Kafka remote storage test programmatically.
"""

from kafka_remote_tester import TestRunner, WorkloadConfig


def main():
    # Create a simple test configuration
    config = WorkloadConfig(
        bootstrap_servers=['localhost:9092'],
        topic='example-test-topic',
        duration=60,  # 1 minute test
        producer_count=2,
        consumer_count=1,
        message_size=1024,  # 1 KB messages
        messages_per_second=100,
        workload_type='sequential'
    )
    
    # Create and run test
    runner = TestRunner(
        config=config,
        test_name='simple_example',
        output_dir='results/examples'
    )
    
    print("Starting simple Kafka test...")
    results = runner.run()
    
    print("\nTest completed!")
    print(f"Results saved to: results/examples/")


if __name__ == '__main__':
    main()
