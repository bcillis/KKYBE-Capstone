#!/usr/bin/env python3
"""
Example: Compare performance of different remote storage plugin configurations.
"""

import json
from kafka_remote_tester import TestRunner, WorkloadConfig


def run_comparison_test(plugin_name, config_overrides=None):
    """Run a test with specific plugin configuration."""
    
    # Base configuration
    config = WorkloadConfig(
        bootstrap_servers=['localhost:9092'],
        topic=f'{plugin_name}-comparison-test',
        duration=180,  # 3 minutes
        producer_count=3,
        consumer_count=2,
        message_size=2048,
        messages_per_second=500,
        workload_type='mixed'
    )
    
    # Apply overrides if provided
    if config_overrides:
        for key, value in config_overrides.items():
            setattr(config, key, value)
    
    # Run test
    runner = TestRunner(
        config=config,
        test_name=f'{plugin_name}_comparison',
        output_dir='results/comparison'
    )
    
    print(f"\n{'='*60}")
    print(f"Running test for: {plugin_name}")
    print(f"{'='*60}\n")
    
    results = runner.run()
    return results


def main():
    """Compare different plugin configurations."""
    
    print("Starting plugin comparison tests...")
    print("This will run multiple tests to compare performance.\n")
    
    # Test configurations to compare
    test_configs = [
        {
            'name': 'baseline_no_cache',
            'overrides': {'topic': 'test-no-cache'}
        },
        {
            'name': 'with_cache',
            'overrides': {'topic': 'test-with-cache'}
        },
        {
            'name': 'high_throughput',
            'overrides': {
                'topic': 'test-high-throughput',
                'producer_count': 5,
                'messages_per_second': 1000
            }
        }
    ]
    
    # Run all tests and collect results
    all_results = []
    for test_config in test_configs:
        results = run_comparison_test(
            test_config['name'],
            test_config.get('overrides')
        )
        all_results.append({
            'name': test_config['name'],
            'results': results.to_dict()
        })
    
    # Save comparison summary
    with open('results/comparison/summary.json', 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print("\n" + "="*60)
    print("COMPARISON COMPLETE")
    print("="*60)
    print("\nSummary saved to: results/comparison/summary.json")
    
    # Print quick comparison
    print("\nQuick Performance Comparison:")
    print("-" * 60)
    for result in all_results:
        name = result['name']
        metrics = result['results']['metrics']
        
        produce_throughput = metrics.get('throughput', {}).get('produce', {})
        produce_latency = metrics.get('latency', {}).get('produce', {})
        
        print(f"\n{name}:")
        print(f"  Throughput: {produce_throughput.get('avg_ops_per_second', 0):.2f} ops/s")
        print(f"  Latency P95: {produce_latency.get('p95', 0):.2f} ms")
        print(f"  Latency P99: {produce_latency.get('p99', 0):.2f} ms")


if __name__ == '__main__':
    main()
