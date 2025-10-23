```mermaid
classDiagram

    class Topic {
        +name: String
        +retentionPeriod: Duration
    }

    class Partition {
        +partitionId: Int
        +leaderBroker: String
    }

    class RecordBatch {
        +batchId: String
        +timestamp: DateTime
    }

    class Record {
        +offset: Long
        +key: String
        +value: String
        +timestamp: DateTime
    }

    class Broker {
        +brokerId: Int
        +host: String
        +status: String
    }

    class LogSegment {
        +segmentId: String
        +startOffset: Long
        +endOffset: Long
        +createdAt: DateTime
    }

    class StorageTier {
        +tierType: String  // e.g. "Hot" or "Cold"
        +location: String  // disk path or S3 bucket
    }

    class Transaction {
        +transactionId: String
        +state: String
        +startedAt: DateTime
        +committedAt: DateTime
    }

    %% === RELATIONSHIPS AND MULTIPLICITIES ===
    Topic "1" --> "1..*" Partition : contains >
    Partition "1" --> "1..*" LogSegment : stores >
    LogSegment "1" --> "1..*" RecordBatch : holds >
    RecordBatch "1" --> "1..*" Record : includes >
    Broker "1" --> "0..*" Partition : manages >
    LogSegment "1" --> "1" StorageTier : resides in >
    Transaction "1" --> "0..*" Record : affects >
```