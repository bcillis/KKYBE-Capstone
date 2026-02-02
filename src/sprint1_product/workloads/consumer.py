"""Kafka consumer workload generators."""

import time
import threading
from typing import Optional, Callable
from kafka import KafkaConsumer
from kafka.errors import KafkaError
import logging

logger = logging.getLogger(__name__)


class WorkloadConsumer:
    """Consumer for testing read workloads."""
    
    def __init__(self, bootstrap_servers: list, topic: str,
                 consumer_id: int = 0,
                 group_id: Optional[str] = None,
                 metrics_callback: Optional[Callable] = None):
        """
        Initialize consumer.
        
        Args:
            bootstrap_servers: Kafka broker addresses
            topic: Topic to consume from
            consumer_id: Unique ID for this consumer
            group_id: Consumer group ID
            metrics_callback: Callback function for recording metrics
        """
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.consumer_id = consumer_id
        self.group_id = group_id or f"test-consumer-group-{consumer_id}"
        self.metrics_callback = metrics_callback
        
        self.consumer = None
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        # Statistics
        self.messages_consumed = 0
        self.bytes_consumed = 0
        self.errors = 0
    
    def _create_consumer(self, **kwargs):
        """Create Kafka consumer instance."""
        config = {
            'bootstrap_servers': self.bootstrap_servers,
            'group_id': self.group_id,
            'auto_offset_reset': 'earliest',
            'enable_auto_commit': True,
            'session_timeout_ms': 10000,
            'max_poll_records': 500,
        }
        config.update(kwargs)
        
        self.consumer = KafkaConsumer(self.topic, **config)
    
    def start(self, duration: int = 300):
        """
        Start consuming messages.
        
        Args:
            duration: Duration to consume for in seconds
        """
        self._create_consumer()
        self.running = True
        self.duration = duration
        self.thread = threading.Thread(target=self._consume_loop, daemon=True)
        self.thread.start()
    
    def _consume_loop(self):
        """Main consumption loop."""
        start_time = time.time()
        
        while self.running and (time.time() - start_time) < self.duration:
            try:
                # Poll for messages
                poll_start = time.time()
                records = self.consumer.poll(timeout_ms=1000)
                
                if not records:
                    continue
                
                # Process records
                for topic_partition, messages in records.items():
                    for message in messages:
                        # Calculate fetch latency (approximation)
                        latency_ms = (time.time() - poll_start) * 1000 / len(messages)
                        
                        # Record metrics
                        if self.metrics_callback:
                            self.metrics_callback('consume', latency_ms, len(message.value))
                        
                        self.messages_consumed += 1
                        self.bytes_consumed += len(message.value)
                
            except KafkaError as e:
                logger.error(f"Consumer {self.consumer_id}: Error consuming: {e}")
                self.errors += 1
            except Exception as e:
                logger.error(f"Consumer {self.consumer_id}: Unexpected error: {e}")
                self.errors += 1
    
    def stop(self):
        """Stop consuming messages."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=10)
        if self.consumer:
            self.consumer.close()
    
    def get_stats(self):
        """Get consumer statistics."""
        return {
            'consumer_id': self.consumer_id,
            'messages_consumed': self.messages_consumed,
            'bytes_consumed': self.bytes_consumed,
            'errors': self.errors
        }


class SeekingConsumer(WorkloadConsumer):
    """Consumer that seeks to specific offsets to test remote fetches."""
    
    def __init__(self, *args, seek_pattern: str = "random", **kwargs):
        """
        Initialize seeking consumer.
        
        Args:
            seek_pattern: Pattern for seeking (random, sequential, backward)
        """
        super().__init__(*args, **kwargs)
        self.seek_pattern = seek_pattern
    
    def _consume_loop(self):
        """Consumption loop with seeking."""
        start_time = time.time()
        
        # Get partition assignments
        self.consumer.poll(timeout_ms=1000)
        partitions = self.consumer.assignment()
        
        while self.running and (time.time() - start_time) < self.duration:
            try:
                # Perform seek operation based on pattern
                if self.seek_pattern == "random" and partitions:
                    # Seek to random positions
                    for partition in partitions:
                        # Get beginning and end offsets
                        beginning = self.consumer.beginning_offsets([partition])[partition]
                        end = self.consumer.end_offsets([partition])[partition]
                        
                        if end > beginning:
                            import random
                            offset = random.randint(beginning, end - 1)
                            self.consumer.seek(partition, offset)
                
                # Poll and process messages
                poll_start = time.time()
                records = self.consumer.poll(timeout_ms=1000)
                
                if records:
                    for topic_partition, messages in records.items():
                        for message in messages:
                            latency_ms = (time.time() - poll_start) * 1000 / len(messages)
                            
                            # Record as fetch since we're seeking
                            if self.metrics_callback:
                                self.metrics_callback('fetch', latency_ms, len(message.value))
                            
                            self.messages_consumed += 1
                            self.bytes_consumed += len(message.value)
                
                time.sleep(0.1)  # Small delay between seeks
                
            except Exception as e:
                logger.error(f"Seeking consumer error: {e}")
                self.errors += 1
