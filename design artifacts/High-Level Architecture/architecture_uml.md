```plantuml
@startuml
title Kafka Tiered Storage Benchmark Harness - High-Level Architecture

' ========= LOOK & FEEL (dark) =========
skinparam backgroundColor #0f1216
skinparam defaultFontColor #e8eef4
skinparam shadowing false
skinparam packageStyle rectangle
skinparam componentStyle rectangle
skinparam roundcorner 0

skinparam BorderColor #7f8a94
skinparam ArrowColor  #c8d2da

skinparam packageBorderColor #7f8a94
skinparam packageFontColor   #e8eef4
skinparam packageBackgroundColor #343941

skinparam rectangleBorderColor #c0c8d0
skinparam rectangleFontColor   #e8eef4
skinparam rectangleBackgroundColor #14181d

skinparam wrapWidth 220
skinparam maxMessageSize 220

' ========= MAIN STRUCTURE =========
top to bottom direction

' =========================
' Client Machines (top)
' =========================
package "Client Machines" as CM #3a3f46 {
  rectangle "CLI Runner" as CLI
  rectangle "Web Browser" as WB
  CLI -[hidden]right-> WB
}

' =========================
' Prototype Host (middle)
' =========================
package "Prototype Host" as PH #343941 {

  ' define Application layer FIRST (helps keep Web/API to the right)
  package "Application Logic Layer" as AL #2f343c {
    rectangle "Kafka Remote Test Runner" as Runner
    rectangle "Producer/Consumer\nWorkloads" as Workloads
    rectangle "Metrics Collector + Cost\nCalculator" as Metrics
    rectangle "Storage Plugin Loader" as Plugin

    Workloads -[hidden]right-> Metrics
    Metrics   -[hidden]right-> Plugin
  }

  package "Web/API Layer" as WA #2f343c {
    rectangle "Flask Web Interface\n(web_interface/app.py)" as Flask
  }

  ' keep Web/API visually top-right-ish
  Runner -[hidden]right-> Flask
  Flask  -[hidden]up-> Runner

  package "Storage.Layer" as SL #2f343c {
    rectangle "Local Results\n(test_history.json)" as LocalResults
    rectangle "Remote Object Storage\n(S3/Azure/Local)" as RemoteStore
    rectangle "YAML Configs\n(config/*.yaml)" as YAML

    LocalResults -[hidden]right-> RemoteStore
    RemoteStore  -[hidden]right-> YAML
  }

  ' keep layers vertically ordered inside Prototype Host
  WA -[hidden]down-> AL
  AL -[hidden]down-> SL
}

' =========================
' External Integrations (bottom)
' =========================
package "External Integrations" as EXT #3a3f46 {
  rectangle "Kafka Cluster" as Kafka
  rectangle "S3/Azure Storage Services" as ObjStore
  Kafka -[hidden]right-> ObjStore
}

' =========================
' Right-side callouts (FORCED right + stacked)
' =========================
rectangle "Interface Contracts:\n- REST/JSON (Web UI)\n- CLI flags and config files\n- Structured error logging" as Contracts
rectangle "Error Handling Strategies:\n- Retry w/ exponential\n  backoff\n- Timeouts on storage\n  operations\n- Local fallback when\n  remote unavailable" as Errors
rectangle "Storage Layer:\n- Pluggable storage\n  backends\n- Local cache for artifacts\n- Remote upload retries" as StorageNotes

' HARD pin: callouts to the RIGHT of Prototype Host, stacked top->bottom
PH        -[hidden]right-> Contracts
Contracts -[hidden]down->  Errors
Errors    -[hidden]down->  StorageNotes

' HARD pin: External Integrations BELOW Prototype Host (landscape)
PH -[hidden]down-> EXT

' HARD pin: Client Machines ABOVE Prototype Host
CM -[hidden]down-> PH

' =========================
' Flows (arrows + labels)
' =========================
CLI --> Runner : CLI flags / config
WB  --> Flask  : REST/JSON
Flask --> Runner : start runs / query status

Runner --> YAML : load configs
Runner --> Workloads : execute workload plan
Workloads --> Kafka : produce / consume traffic

Runner --> Metrics : begin collection + aggregation
Kafka --> Metrics : broker metrics (e.g., JMX)\n+ system monitors
Metrics --> LocalResults : write aggregated results

Runner --> Plugin : load/configure plugin backend
Plugin --> RemoteStore : upload/download artifacts
RemoteStore --> ObjStore : remote operations
Plugin --> LocalResults : local cache of artifacts\n+ run metadata

Flask --> LocalResults : read test history\n+ render results

' callout connectors (solid like your target screenshot)
WA     --> Contracts
Runner --> Errors
Plugin --> StorageNotes

@enduml
```
