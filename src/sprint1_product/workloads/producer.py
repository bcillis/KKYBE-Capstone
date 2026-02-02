"""Kafka producer workload generators."""

import time
import random
import string
import threading
from typing import Optional, Callable
from kafka import KafkaProducer
from kafka.errors import KafkaError
import logging

logger = logging.getLogger(__name__)


class WorkloadProducer:
    """Base producer for generating test workloads."""
    
    def __init__(self, bootstrap_servers: list, topic: str, 
                 message_size: int = 1024,
                 producer_id: int = 0,
                 metrics_callback: Optional[Callable] = None):
        """
        Initialize producer.
        
        Args:
            bootstrap_servers: Kafka broker addresses
            topic: Topic to produce to
            message_size: Size of each message in bytes
            producer_id: Unique ID for this producer
            metrics_callback: Callback function for recording metrics
        """
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.message_size = message_size
        self.producer_id = producer_id
        self.metrics_callback = metrics_callback
        
        self.producer = None
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        # Statistics
        self.messages_sent = 0
        self.bytes_sent = 0
        self.errors = 0
    
    def _create_producer(self, **kwargs):
        """Create Kafka producer instance."""
        config = {
            'bootstrap_servers': self.bootstrap_servers,
            'acks': 'all',
            'retries': 3,
            'max_in_flight_requests_per_connection': 5,
        }
        config.update(kwargs)
        
        self.producer = KafkaProducer(**config)
    
    def _generate_message(self, key: Optional[str] = None) -> bytes:
        """Generate a random message of specified size."""
        # Use deterministic content for reproducibility
        content = ''.join(random.choices(string.ascii_letters + string.digits, 
                                        k=self.message_size))
        return content.encode('utf-8')
    
    def _send_message(self, key: Optional[str] = None, value: Optional[bytes] = None):
        """Send a single message and record metrics."""
        if value is None:
            value = self._generate_message(key)
        
        start_time = time.time()
        
        try:
            # Send message
            future = self.producer.send(
                self.topic,
                key=key.encode('utf-8') if key else None,
                value=value
            )
            
            # Wait for send to complete
            record_metadata = future.get(timeout=10)
            
            # Calculate latency
            latency_ms = (time.time() - start_time) * 1000
            
            # Record metrics
            if self.metrics_callback:
                self.metrics_callback('produce', latency_ms, len(value))
            
            self.messages_sent += 1
            self.bytes_sent += len(value)
            
        except KafkaError as e:
            logger.error(f"Producer {self.producer_id}: Error sending message: {e}")
            self.errors += 1
    
    def start(self):
        """Start producing messages."""
        raise NotImplementedError("Subclasses must implement start()")
    
    def stop(self):
        """Stop producing messages."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=10)
        if self.producer:
            self.producer.flush()
            self.producer.close()
    
    def get_stats(self):
        """Get producer statistics."""
        return {
            'producer_id': self.producer_id,
            'messages_sent': self.messages_sent,
            'bytes_sent': self.bytes_sent,
            'errors': self.errors
        }


class SequentialProducer(WorkloadProducer):
    """Producer with sequential key generation."""
    
    def __init__(self, *args, messages_per_second: int = 100, 
                 duration: int = 300, **kwargs):
        super().__init__(*args, **kwargs)
        self.messages_per_second = messages_per_second
        self.duration = duration
        self.key_counter = 0
    
    def start(self):
        """Start sequential production."""
        self._create_producer()
        self.running = True
        self.thread = threading.Thread(target=self._produce_loop, daemon=True)
        self.thread.start()
    
    def _produce_loop(self):
        """Main production loop."""
        start_time = time.time()
        interval = 1.0 / self.messages_per_second
        
        while self.running and (time.time() - start_time) < self.duration:
            key = f"key-{self.key_counter}"
            self._send_message(key=key)
            self.key_counter += 1
            
            # Rate limiting
            time.sleep(interval)


class RandomProducer(WorkloadProducer):
    """Producer with random key distribution."""
    
    def __init__(self, *args, messages_per_second: int = 100,
                 duration: int = 300, key_space: int = 10000, **kwargs):
        super().__init__(*args, **kwargs)
        self.messages_per_second = messages_per_second
        self.duration = duration
        self.key_space = key_space
    
    def start(self):
        """Start random production."""
        self._create_producer()
        self.running = True
        self.thread = threading.Thread(target=self._produce_loop, daemon=True)
        self.thread.start()
    
    def _produce_loop(self):
        """Main production loop."""
        start_time = time.time()
        interval = 1.0 / self.messages_per_second
        
        while self.running and (time.time() - start_time) < self.duration:
            # Random key from key space
            key = f"key-{random.randint(0, self.key_space - 1)}"
            self._send_message(key=key)
            
            # Rate limiting
            time.sleep(interval)


class TransactionalProducer(WorkloadProducer):
    """Producer with transactional semantics."""
    
    def __init__(self, *args, messages_per_second: int = 100,
                 duration: int = 300, transaction_size: int = 100,
                 transactional_id: Optional[str] = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.messages_per_second = messages_per_second
        self.duration = duration
        self.transaction_size = transaction_size
        self.transactional_id = transactional_id or f"txn-producer-{self.producer_id}"
        self.key_counter = 0
    
    def _create_producer(self, **kwargs):
        """Create transactional producer."""
        config = {
            'bootstrap_servers': self.bootstrap_servers,
            'transactional_id': self.transactional_id,
            'acks': 'all',
            'enable_idempotence': True,
        }
        config.update(kwargs)
        
        self.producer = KafkaProducer(**config)
        self.producer.init_transactions()
    
    def start(self):
        """Start transactional production."""
        self._create_producer()
        self.running = True
        self.thread = threading.Thread(target=self._produce_loop, daemon=True)
        self.thread.start()
    
    def _produce_loop(self):
        """Main production loop with transactions."""
        start_time = time.time()
        interval = 1.0 / self.messages_per_second
        
        while self.running and (time.time() - start_time) < self.duration:
            try:
                # Begin transaction
                self.producer.begin_transaction()
                
                # Send batch of messages
                for _ in range(self.transaction_size):
                    if not self.running:
                        break
                    
                    key = f"key-{self.key_counter}"
                    self._send_message(key=key)
                    self.key_counter += 1
                    
                    time.sleep(interval)
                
                # Commit transaction
                self.producer.commit_transaction()
                
            except Exception as e:
                logger.error(f"Transaction error: {e}")
                try:
                    self.producer.abort_transaction()
                except:
                    pass
                self.errors += 1
