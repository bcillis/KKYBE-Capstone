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
| TC-01 | | | | | |
| TC-02 | | | | | |
| TC-03 | | | | | |
| TC-04 | | | | | |
| TC-05 | | | | | |
| TC-06 | | | | | |
| TC-07 | | | | | |
| TC-08 | | | | | |
| TC-09 | | | | | |
| TC-10 | | | | | |
| TC-11 | | | | | |
| TC-12 | | | | | |
| TC-13 | | | | | |
| TC-14 | | | | | |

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
