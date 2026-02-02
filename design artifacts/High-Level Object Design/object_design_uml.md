```mermaid
classDiagram

    class Config {
        +load(path: String)
        +brokerList: List~String~
        +workloadProfile: String
    }

    class TestRunner {
        +run(config: Config)
        +results: TestResults
    }

    class WorkloadProducer {
        +start()
        +stop()
    }

    class WorkloadConsumer {
        +start()
        +stop()
    }

    class MetricsCollector {
        +collect()
        +report(): MetricsReport
    }

    class CostCalculator {
        +calculate(metrics: MetricsReport): CostEstimate
    }

    class StoragePlugin {
        <<interface>>
        +upload(path: String)
        +download(key: String)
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

    class WebInterfaceApp {
        +start()
        +routes(): List~Route~
    }

    class TestResults {
        +summary: String
        +artifacts: List~String~
    }

    %% === RELATIONSHIPS AND MULTIPLICITIES ===
    WebInterfaceApp "1" --> "1" TestRunner : triggers >
    TestRunner "1" --> "1" Config : uses >
    TestRunner "1" --> "1" MetricsCollector : aggregates >
    MetricsCollector "1" --> "1" CostCalculator : computes >
    TestRunner "1" --> "1..*" WorkloadProducer : runs >
    TestRunner "1" --> "1..*" WorkloadConsumer : runs >
    TestRunner "1" --> "0..1" StoragePlugin : uploads >
    StoragePlugin <|.. LocalPlugin
    StoragePlugin <|.. S3Plugin
    StoragePlugin <|.. AzurePlugin
    TestRunner "1" --> "1" TestResults : outputs >
```