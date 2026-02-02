```mermaid
graph TD

    %% ==== CLIENT SIDE ====
    subgraph ClientSide["<<device>> Client Machines"]
        WebBrowser["<<executionEnvironment>> Web Browser"]
        CLIClient["<<executionEnvironment>> CLI Runner"]
    end

    %% ==== SERVER SIDE ====
    subgraph ServerSide["<<device>> Prototype Host"]

        subgraph WebTier["<<executionEnvironment>> Web/API Layer"]
            WebUI["Flask Web Interface (web_interface/app.py)"]
        end

        subgraph AppTier["<<executionEnvironment>> Application Logic Layer"]
            TestRunner["Kafka Remote Test Runner"]
            Workloads["Producer/Consumer Workloads"]
            MetricsCollector["Metrics Collector + Cost Calculator"]
            PluginLoader["Storage Plugin Loader"]
        end

        subgraph StorageTier["<<executionEnvironment>> Storage Layer"]
            LocalStorage["Local Results (test_history.json)"]
            ObjectStorage["Remote Object Storage (S3/Azure/Local)"]
            ConfigFiles["YAML Configs (config/*.yaml)"]
        end

    end

    %% ==== EXTERNAL SYSTEMS ====
    subgraph ExternalSystems["<<device>> External Integrations"]
        KafkaCluster["Kafka Cluster"]
        RemoteProviders["S3/Azure Storage Services"]
    end

    %% ==== CONNECTIONS ====
    WebBrowser --> WebUI
    CLIClient --> TestRunner
    WebUI --> TestRunner
    TestRunner --> Workloads
    TestRunner --> MetricsCollector
    TestRunner --> PluginLoader
    PluginLoader --> ObjectStorage
    TestRunner --> LocalStorage
    TestRunner --> ConfigFiles
    Workloads --> KafkaCluster
    ObjectStorage --> RemoteProviders

    %% ==== DESCRIPTIVE NODES (replacing inline notes) ====
    ErrorHandling["Error Handling Strategies:
    - Retry with exponential backoff
    - Timeouts on storage operations
    - Local fallback when remote unavailable"]

    InterfaceContracts["Interface Contracts:
    - REST/JSON (Web UI)
    - CLI flags and config files
    - Structured error logging"]

    StorageResilience["Storage Layer:
    - Pluggable storage backends
    - Local cache for artifacts
    - Remote upload retries"]

    %% ==== CONTEXT LINKS ====
    WebUI --> InterfaceContracts
    TestRunner --> ErrorHandling
    PluginLoader --> StorageResilience
```