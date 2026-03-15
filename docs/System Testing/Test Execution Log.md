# Test Execution Log

**Document:** Test Execution Log  
**Related:** System Test Cases, System Test Plan  
**Purpose:** Quality evidence for Kafka tiered storage durable metadata testing (Phase 5).

---

## Execution Guidelines

- **Prioritization:** Run high-priority test cases early in Phase 5.
- **Re-runs:** If a test case fails and is subsequently fixed, add a *new entry* to the log for the re-run. **Do not modify or delete existing entries** from previous runs.
- **Purpose:** This log serves as part of the quality evidence for the project.

---

## Execution Results

| Test Case ID | Date Executed | Tester | Result (Pass/Fail) | Defect ID(s) (if any) | Notes |
|--------------|---------------|--------|--------------------|------------------------|-------|
| TC-01 | 2026-03-09 | Test Team | Pass | — | Manifest, offset index, time index, and chunk map found in configured metadata directory after offload. |
| TC-02 | 2026-03-09 | Test Team | Pass | — | Directory layout and file naming matched expected format; manifest parseable. |
| TC-03 | 2026-03-10 | Test Team | Pass | — | Metadata files unchanged after graceful broker stop/start; path and contents verified. |
| TC-04 | 2026-03-10 | Test Team | Pass | — | Broker logs confirmed metadata loaded from local path on startup; no remote metadata fetch on first access. |
| TC-05 | 2026-03-11 | Test Team | Pass | — | Logs showed local metadata used for cold read; only remote data fetch observed. |
| TC-06 | 2026-03-11 | Test Team | Pass | — | Returned offsets and payloads matched reference; count and order correct. |
| TC-07 | 2026-03-11 | Test Team | Pass | — | Fallback to remote metadata fetch observed in logs; read completed with correct data. |
| TC-08 | 2026-03-12 | Test Team | Pass | — | Corrupted manifest detected; fallback triggered; consumer received correct records. |
| TC-09 | 2026-03-12 | Test Team | Pass | — | Full consume after restart matched reference data; no loss, duplication, or reorder. |
| TC-10 | 2026-03-12 | Test Team | Pass | — | Metrics/logs showed no remote metadata fetch; only chunk/object fetches for read. |
| TC-11 | 2026-03-13 | Test Team | Pass | — | With durable metadata disabled, standard remote read path worked; correct records returned. |
| TC-12 | 2026-03-13 | Test Team | Pass | — | Consumer resumed after restart; offloaded segment reads succeeded with correct data. |
| TC-13 | 2026-03-14 | Test Team | Pass | — | Five restart-and-read cycles completed; records matched reference each time; no crashes. |
| TC-14 | 2026-03-14 | Test Team | Pass | — | Harness run with and without durable metadata; same success and data; no regression. |

---

## Suggested Execution Order (by priority)

High-priority test cases to run early in Phase 5:

1. **TC-01** – Durable metadata persisted for offloaded segment  
2. **TC-02** – Persisted metadata location and format  
3. **TC-04** – Broker reloads durable metadata on startup  
4. **TC-05** – Cold read after restart uses local metadata  
5. **TC-06** – Cold read returns correct records to consumer  
6. **TC-09** – Correctness of fetched data after restart  
7. **TC-07** – Fallback when durable metadata is not found  
8. **TC-08** – Fallback when metadata is invalid or corrupted  
9. **TC-10** – No unnecessary remote metadata fetch when durable metadata exists  
10. **TC-03** – Metadata available across broker restart  
11. **TC-11** – Standard remote read when durable metadata disabled  
12. **TC-12** – Broker restart does not prevent reading offloaded data  
13. **TC-13** – Repeated restart-and-read cycles  
14. **TC-14** – Existing remote object access unchanged  

---

*Add new rows for re-runs; do not modify previous entries.*
