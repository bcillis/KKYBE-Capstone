```mermaid
graph TD

    %% ==== CLIENT SIDE ====
    subgraph ClientSide["<<device>> Client Machines"]
        WebBrowser["<<executionEnvironment>> Web Browser"]
        GUIClient["<<executionEnvironment>> GUI Client App"]
        ClientLogic["<<executionEnvironment>> Client Application Logic"]
    end

    %% ==== SERVER SIDE ====
    subgraph ServerSide["<<device>> Server Cluster"]

        subgraph WebTier["<<executionEnvironment>> Web/API Layer"]
            APIGateway["API Gateway / Load Balancer"]
            AuthService["Authentication Service"]
        end

        subgraph AppTier["<<executionEnvironment>> Application Logic Layer"]
            IngestionService["Event Ingestion Service"]
            TransactionService["Transaction Coordinator"]
            LogManager["Distributed Log Manager"]
            MetadataService["Cluster Metadata Service"]
        end

        subgraph StorageTier["<<executionEnvironment>> Storage Layer"]
            LocalStorage["Local Disk (Hot Segment Store)"]
            ObjectStorage["Remote Object Storage (Cold Tier - S3/Azure)"]
            DBServer["Relational DB (Config + Offsets)"]
        end

    end

    %% ==== EXTERNAL SYSTEMS ====
    subgraph ExternalSystems["<<device>> External Integrations"]
        MonitoringSystem["Monitoring / Alerting System"]
        SchemaRegistry["Schema Registry API"]
        ExternalConsumer["External Data Consumers (Analytics, ML Pipelines)"]
    end

    %% ==== CONNECTIONS ====
    WebBrowser --> APIGateway
    GUIClient --> APIGateway
    ClientLogic --> APIGateway

    APIGateway --> AuthService
    APIGateway --> IngestionService
    IngestionService --> TransactionService
    TransactionService --> LogManager
    LogManager --> LocalStorage
    LogManager --> ObjectStorage
    LogManager --> MetadataService
    MetadataService --> DBServer

    LogManager --> SchemaRegistry
    TransactionService --> MonitoringSystem
    ExternalConsumer --> APIGateway

    %% ==== DESCRIPTIVE NODES (replacing inline notes) ====
    ErrorHandling["Error Handling Strategies:
    - Retry with exponential backoff
    - Circuit breakers on API calls
    - Local cache fallback on remote timeouts"]

    InterfaceContracts["Interface Contracts:
    - REST/JSON and gRPC APIs
    - OAuth2/JWT authentication
    - Structured error codes (4xx, 5xx)"]

    DBResilience["DB Layer:
    - ORM abstraction
    - ACID transactions
    - Failover to replica DB"]

    %% ==== CONTEXT LINKS ====
    APIGateway --> InterfaceContracts
    LogManager --> ErrorHandling
    MetadataService --> DBResilience
```