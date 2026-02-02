"""
Sample Kafka Remote Storage Plugin Implementation

A reference implementation of a Kafka tiered storage plugin
that can be tested with the kafka_remote_tester framework.
"""

__version__ = "0.1.0"

from kafka_remote_plugin.storage.azure_plugin import AzureRemoteStoragePlugin
from kafka_remote_plugin.storage.s3_plugin import S3RemoteStoragePlugin
from kafka_remote_plugin.storage.local_plugin import LocalFileRemoteStoragePlugin

__all__ = ["AzureRemoteStoragePlugin", "S3RemoteStoragePlugin", "LocalFileRemoteStoragePlugin"]
