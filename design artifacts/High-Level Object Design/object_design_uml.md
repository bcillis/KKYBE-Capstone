classDiagram
direction LR

class Config {
  +load(path: String)
  +brokerList: List~String~
  +workloadProfile: String
  +pluginId: String
  +outputDir: String
  +objectStoreEndpoint: String
}

class KafkaRemoteTestRunner {
  +run(config: Config)
  +resetCluster()
  +results: TestResults
}

class WorkloadPlan {
  +messageSize: int
  +messageCount: long
  +producerConcurrency: int
  +topic: String
  +partitionCount: int
}

class WorkloadProducer {
  +start(plan: WorkloadPlan)
  +stop()
}

class WorkloadConsumer {
  +start(plan: WorkloadPlan)
  +stop()
  +coldRead()
}

class MetricsCollector {
  <<interface>>
  +start()
  +stop()
  +collect(): MetricsReport
}

class KafkaMetricsCollector {
  +source: String
}

class SystemMetricsCollector {
  +source: String
}

class MetricsReport {
  +bytesTransferred: long
  +requestCount: long
  +latencyP50ms: double
  +latencyP95ms: double
  +latencyP99ms: double
  +recoveryTimeMs: long
  +producerThroughputMBps: double
  +consumerThroughputMBps: double
}

class CostCalculator {
  +calculate(m: MetricsReport): CostEstimate
  +pricePerGB: double
  +pricePerRequest: double
}

class CostEstimate {
  +bytesCost: double
  +requestCost: double
  +totalCost: double
}

class StoragePlugin {
  <<interface>>
  +upload(path: String)
  +download(key: String)
  +rangeGet(key: String, start: long, end: long)
}

class StoragePluginLoader {
  +load(pluginId: String): StoragePlugin
}

class LocalPlugin {
  +basePath: String
}

class S3Plugin {
  +bucket: String
}

class AzurePlugin {
  +container: String
}

class RemoteLogLayoutStrategy {
  <<interface>>
  +writeLayout()
  +readLayout()
}

class SegmentBasedLayout {
  +segmentObject: String
  +indexObject: String
}

class ManifestChunkedLayout {
  +chunkSizeBytes: int
  +manifestObject: String
  +chunkPrefix: String
}

class RangeAwareSelectiveFetch {
  +windowBytes: int
  +expandOnSequentialReads: bool
}

class ResultAggregator {
  +aggregate(runId: String): TestResults
  +exportCSV()
  +exportJSON()
}

class ResultStore {
  +write(results: TestResults)
  +read(runId: String): TestResults
  +listRuns(): List~String~
}

class WebInterfaceApp {
  +start()
  +routes(): List~Route~
  +getRunStatus(runId: String)
  +getResults(runId: String)
}

class ErrorHandler {
  +withRetry(op)
  +timeoutMs: int
  +fallbackToLocal: bool
}

class RetryPolicy {
  +maxRetries: int
  +baseDelayMs: int
  +exponentialBackoff: bool
}

class TestResults {
  +runId: String
  +summary: String
  +metrics: MetricsReport
  +cost: CostEstimate
  +artifacts: List~String~
}

WebInterfaceApp "1" --> "1" KafkaRemoteTestRunner : triggers
KafkaRemoteTestRunner "1" --> "1" Config : uses
KafkaRemoteTestRunner "1" --> "1" WorkloadPlan : configures

KafkaRemoteTestRunner "1" --> "1..*" WorkloadProducer : runs
KafkaRemoteTestRunner "1" --> "1..*" WorkloadConsumer : runs

KafkaRemoteTestRunner "1" --> "1..*" MetricsCollector : collects
MetricsCollector <|.. KafkaMetricsCollector
MetricsCollector <|.. SystemMetricsCollector

KafkaRemoteTestRunner "1" --> "1" CostCalculator : computes
CostCalculator "1" --> "1" CostEstimate : outputs

KafkaRemoteTestRunner "1" --> "1" ResultAggregator : aggregates
ResultAggregator "1" --> "1" ResultStore : persists
ResultStore "1" --> "0..*" TestResults : stores

KafkaRemoteTestRunner "1" --> "1" StoragePluginLoader : loads
StoragePluginLoader "1" --> "0..1" StoragePlugin : returns
StoragePlugin <|.. LocalPlugin
StoragePlugin <|.. S3Plugin
StoragePlugin <|.. AzurePlugin

KafkaRemoteTestRunner "1" --> "1" RemoteLogLayoutStrategy : applies
RemoteLogLayoutStrategy <|.. SegmentBasedLayout
RemoteLogLayoutStrategy <|.. ManifestChunkedLayout
RemoteLogLayoutStrategy <|.. RangeAwareSelectiveFetch

StoragePlugin "1" --> "1" ErrorHandler : guarded by
ErrorHandler "1" --> "1" RetryPolicy : uses

KafkaRemoteTestRunner "1" --> "1" TestResults : outputs
