"""Command-line interface for the testing framework."""

import argparse
import logging
import sys
import coloredlogs

from kafka_remote_tester.core.test_runner import TestRunner
from kafka_remote_tester.core.config import WorkloadConfig


def setup_logging(verbose: bool = False):
    """Setup logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    
    # Setup colored logs
    coloredlogs.install(
        level=level,
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        level_styles={
            'debug': {'color': 'blue'},
            'info': {'color': 'green'},
            'warning': {'color': 'yellow'},
            'error': {'color': 'red'},
            'critical': {'color': 'red', 'bold': True},
        }
    )


def create_default_config() -> WorkloadConfig:
    """Create a default configuration for quick testing."""
    return WorkloadConfig(
        duration=60,
        producer_count=2,
        consumer_count=2,
        message_size=1024,
        messages_per_second=100,
        workload_type="sequential",
        bootstrap_servers=["localhost:9092"],
        topic="test-tiered-storage",
        enable_transactions=False
    )


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Kafka Remote Storage Plugin Testing Framework',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run test with YAML configuration
  kafka-remote-test --config config/test.yaml
  
  # Run quick test with defaults
  kafka-remote-test --quick --duration 60
  
  # Run with custom parameters
  kafka-remote-test --bootstrap-servers localhost:9092 \\
                    --topic test-topic \\
                    --duration 300 \\
                    --producers 5 \\
                    --consumers 3 \\
                    --workload-type random
        """
    )
    
    # Configuration options
    config_group = parser.add_mutually_exclusive_group()
    config_group.add_argument(
        '--config', '-c',
        help='Path to YAML configuration file'
    )
    config_group.add_argument(
        '--quick', '-q',
        action='store_true',
        help='Run quick test with default configuration'
    )
    
    # Kafka options
    kafka_group = parser.add_argument_group('Kafka Configuration')
    kafka_group.add_argument(
        '--bootstrap-servers', '-b',
        nargs='+',
        help='Kafka bootstrap servers (e.g., localhost:9092)'
    )
    kafka_group.add_argument(
        '--topic', '-t',
        help='Kafka topic name'
    )
    
    # Workload options
    workload_group = parser.add_argument_group('Workload Configuration')
    workload_group.add_argument(
        '--duration', '-d',
        type=int,
        help='Test duration in seconds'
    )
    workload_group.add_argument(
        '--producers', '-p',
        type=int,
        help='Number of producer instances'
    )
    workload_group.add_argument(
        '--consumers',
        type=int,
        help='Number of consumer instances'
    )
    workload_group.add_argument(
        '--message-size', '-s',
        type=int,
        help='Message size in bytes'
    )
    workload_group.add_argument(
        '--messages-per-second', '-r',
        type=int,
        help='Target messages per second (across all producers)'
    )
    workload_group.add_argument(
        '--workload-type', '-w',
        choices=['sequential', 'random', 'transactional', 'mixed'],
        help='Type of workload pattern'
    )
    workload_group.add_argument(
        '--enable-transactions',
        action='store_true',
        help='Enable transactional producers'
    )
    
    # Output options
    output_group = parser.add_argument_group('Output Configuration')
    output_group.add_argument(
        '--output-dir', '-o',
        default='results',
        help='Output directory for results (default: results)'
    )
    output_group.add_argument(
        '--test-name', '-n',
        help='Name for this test run'
    )
    
    # Other options
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 0.1.0'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)
    
    try:
        # Load or create configuration
        if args.config:
            logger.info(f"Loading configuration from {args.config}")
            runner = TestRunner.from_yaml(args.config)
        else:
            # Start with default or quick config
            config = create_default_config()
            
            # Override with command-line arguments
            if args.bootstrap_servers:
                config.bootstrap_servers = args.bootstrap_servers
            if args.topic:
                config.topic = args.topic
            if args.duration:
                config.duration = args.duration
            if args.producers:
                config.producer_count = args.producers
            if args.consumers:
                config.consumer_count = args.consumers
            if args.message_size:
                config.message_size = args.message_size
            if args.messages_per_second:
                config.messages_per_second = args.messages_per_second
            if args.workload_type:
                config.workload_type = args.workload_type
            if args.enable_transactions:
                config.enable_transactions = True
            
            test_name = args.test_name or "kafka_test"
            
            runner = TestRunner(
                config=config,
                test_name=test_name,
                output_dir=args.output_dir
            )
        
        # Run the test
        logger.info("Starting Kafka remote storage test...")
        results = runner.run()
        
        logger.info("Test completed successfully!")
        return 0
        
    except KeyboardInterrupt:
        logger.warning("Test interrupted by user")
        return 130
    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=args.verbose)
        return 1


if __name__ == '__main__':
    sys.exit(main())
