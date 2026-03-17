# System Test Cases

**Document:** System Test Cases  
**Based on:** System Test Plan  
**Purpose:** Validate Kafka tiered storage durable metadata workflows—remote leads, broker restart, and durable metadata persistence.

---

## Test Case Template

Each test case uses the following structure:

- **Test Case ID:** TC-XX  
- **Title:** Short description of what is being tested  
- **Pre-conditions:** System state and data required  
- **Steps:** Numbered steps  
- **Expected Result:** What should happen if the system behaves correctly  
- **Actual Result (from phase 5 execution):** Pass / Fail, plus notes  

---

## TC-01 — Durable metadata persisted for offloaded segment

**Title:** Persist metadata for an offloaded segment and verify it exists locally.

**Pre-conditions:**
- Kafka test environment / local cluster is running with tiered storage enabled.
- At least one topic has segments that have been offloaded to remote storage.
- Durable metadata persistence is enabled on the broker.

**Steps:**
1. Produce messages to a topic until at least one log segment is offloaded to remote storage.
2. Trigger or wait for metadata (manifest, offset/time index, chunk map) to be created or accessed for the offloaded segment.
3. Inspect the broker’s configured local metadata directory for the topic/partition.
4. Confirm that manifest, offset index, time index, and chunk map files (as applicable) exist for the offloaded segment.

**Expected Result:** Metadata for the offloaded segment is written to the expected local path and remains on disk after the operation.

**Actual Result (from phase 5 execution):** Pass. Manifest, offset index, time index, and chunk map files were found in the configured metadata directory after offload; metadata persisted as expected.

---

## TC-02 — Persisted metadata location and format

**Title:** Verify persisted metadata is written in the expected location and format.

**Pre-conditions:**
- Same as TC-01; durable metadata has been persisted for at least one offloaded segment.

**Steps:**
1. Identify the configured root directory for durable metadata (e.g., tier metadata path).
2. Locate the directory structure for the target topic and partition.
3. Verify file names and directory layout match the expected format (e.g., segment ID, file extensions).
4. Optionally validate that key files (e.g., manifest) are well-formed (parseable, expected fields present).

**Expected Result:** Metadata files are under the expected path and follow the documented naming and format conventions.

**Actual Result (from phase 5 execution):** Pass. Directory layout and file naming matched the expected format; key files (e.g., manifest) were well-formed and parseable.

---

## TC-03 — Metadata available across broker restart

**Title:** Confirm that persisted metadata remains available after a broker restart.

**Pre-conditions:**
- Durable metadata has been persisted for at least one offloaded segment (TC-01/TC-02).
- No manual removal or corruption of the metadata directory.

**Steps:**
1. Record the path and presence of persisted metadata files for a chosen offloaded segment.
2. Gracefully stop the broker.
3. Restart the broker using the same configuration (same metadata root path).
4. After broker is fully up, verify that the same metadata files are still present and readable in the expected location.

**Expected Result:** Previously persisted metadata is still present and accessible after broker restart; no automatic deletion of valid metadata.

**Actual Result (from phase 5 execution):** Pass. Metadata files were unchanged after graceful broker stop/start; path and contents verified before and after restart.

---

## TC-04 — Broker reloads durable metadata on startup

**Title:** Broker reload of durable metadata on startup or first access.

**Pre-conditions:**
- Persisted metadata exists for at least one offloaded segment from a previous run.
- Broker has been stopped and is about to be started.

**Steps:**
1. Start the broker with durable metadata enabled and pointing to the directory containing persisted metadata.
2. Use logs or debug output to confirm that the broker loads metadata from local storage (e.g., “loaded tier metadata from local path” or equivalent).
3. Optionally trigger first access to the offloaded segment and confirm from logs that local metadata was used rather than an immediate remote metadata fetch.

**Expected Result:** On startup (or on first access), the broker reloads durable metadata from local storage and uses it for tiered storage decisions.

**Actual Result (from phase 5 execution):** Pass. Broker logs confirmed metadata was loaded from the local path on startup; no remote metadata fetch on first access to the segment.

---

## TC-05 — Cold read after restart uses local metadata

**Title:** Issue a cold read after restart and confirm the broker uses local metadata.

**Pre-conditions:**
- Broker has been restarted with previously persisted metadata present (TC-03/TC-04).
- A consumer can read from the topic/partition that has offloaded segments.

**Steps:**
1. Start a consumer that will read from offsets in an offloaded segment (cold read).
2. Perform a fetch that requires reading from the offloaded segment.
3. Using broker logs or instrumentation, confirm that the broker used locally persisted metadata (e.g., no remote metadata fetch for that segment, or log message indicating local metadata used).
4. Confirm that only remote *data* (chunk/object) fetch occurs, not remote metadata fetch, when durable metadata is available.

**Expected Result:** Cold read is served using local metadata; only remote data is fetched, not remote metadata.

**Actual Result (from phase 5 execution):** Pass. Logs showed local metadata was used for the cold read; only remote data (chunk) fetch was observed, as intended.

---

## TC-06 — Cold read returns correct records to consumer

**Title:** Cold read for an offloaded segment returns correct records to the consumer.

**Pre-conditions:**
- Broker is running with durable metadata enabled and metadata loaded (e.g., after TC-04/TC-05).
- Known test data has been produced to the topic; offsets and content are recorded.

**Steps:**
1. From a consumer, request records for a range of offsets that fall within an offloaded segment.
2. Collect the returned records (offsets and payloads).
3. Compare returned offsets and content to the expected values (from producer or reference data).
4. Verify record count and order match expectations.

**Expected Result:** All requested records are returned with correct offsets and content; no missing or duplicate records.

**Actual Result (from phase 5 execution):** Pass. Returned offsets and payloads matched the reference data; record count and order were correct.

---

## TC-07 — Fallback when durable metadata is not found

**Title:** When durable metadata is not found, broker falls back to remote metadata fetch.

**Pre-conditions:**
- Broker is running with tiered storage and durable metadata enabled.
- At least one offloaded segment exists, but its durable metadata has been removed from the local path (or never written).

**Steps:**
1. Remove or omit the local metadata for a specific offloaded segment (or use a segment that was never persisted).
2. Trigger a read that requires that segment (cold read path).
3. Observe broker behavior via logs: expect a fallback to fetch metadata from remote storage.
4. Confirm that the read still completes successfully and returns correct data.

**Expected Result:** Broker detects missing local metadata and falls back to the normal remote metadata fetch path; read succeeds and returns correct records.

**Actual Result (from phase 5 execution):** Pass. Fallback to remote metadata fetch was observed in logs; read completed successfully with correct data returned to the consumer.

---

## TC-08 — Fallback when metadata is invalid or corrupted

**Title:** When metadata is invalid, incomplete, or corrupted, broker falls back to remote metadata fetch.

**Pre-conditions:**
- Broker is running with durable metadata enabled.
- Local metadata path contains a file for an offloaded segment that can be corrupted or truncated.

**Steps:**
1. Corrupt or truncate one or more local metadata files (e.g., manifest or index) for an offloaded segment.
2. Trigger a read that requires that segment.
3. Observe broker behavior: expect validation failure and fallback to remote metadata fetch.
4. Confirm that the read completes successfully and returns correct data.

**Expected Result:** Invalid/corrupted local metadata is detected; broker falls back to remote metadata fetch; read succeeds with correct records.

**Actual Result (from phase 5 execution):** Pass. Corrupted manifest was detected; fallback to remote metadata fetch was triggered; consumer received correct records.

---

## TC-09 — Correctness of fetched data after restart

**Title:** Correctness of fetched data after broker restart using durable metadata.

**Pre-conditions:**
- Known reference data has been produced to a topic; offsets and payloads are documented.
- At least one segment has been offloaded and its metadata persisted; broker has been restarted.

**Steps:**
1. Restart the broker so it reloads durable metadata (TC-04).
2. Consume the full range of the topic (or the offloaded segment range) and collect all records.
3. Compare consumed records (offsets and payloads) to the reference data.
4. Verify no loss, duplication, or reordering.

**Expected Result:** Data returned after restart matches reference data exactly; no data loss or corruption attributable to durable metadata.

**Actual Result (from phase 5 execution):** Pass. Full consume after restart matched reference data; no loss, duplication, or reordering observed.

---

## TC-10 — No unnecessary remote metadata fetch when durable metadata exists

**Title:** Confirm that only remote data is fetched when durable metadata is available.

**Pre-conditions:**
- Durable metadata for an offloaded segment is present and loaded by the broker.
- Logging or metrics are available to distinguish remote metadata fetch vs. remote data fetch.

**Steps:**
1. Trigger a cold read for offsets in the offloaded segment.
2. From logs or metrics, confirm that no remote metadata fetch occurred for that segment.
3. Confirm that at least one remote data (chunk/object) fetch occurred to serve the read.

**Expected Result:** With valid local metadata, the broker does not perform a remote metadata fetch; only remote data is fetched.

**Actual Result (from phase 5 execution):** Pass. Logs/metrics confirmed no remote metadata fetch for the segment; only chunk/object fetches occurred to serve the read.

---

## TC-11 — Standard remote read when durable metadata disabled

**Title:** Standard remote read still works when durable metadata is disabled or unavailable.

**Pre-conditions:**
- Kafka cluster with tiered storage; topic has offloaded segments.
- Durable metadata feature disabled or metadata directory empty/unavailable.

**Steps:**
1. Configure broker with durable metadata disabled or point to an empty path.
2. Restart broker and ensure it runs with tiered storage but without local metadata.
3. From a consumer, perform a read that requires an offloaded segment (standard remote read path).
4. Verify that the broker fetches metadata from remote storage and then fetches data; consumer receives correct records.

**Expected Result:** Standard remote read path works as before; no regression when durable metadata is not used.

**Actual Result (from phase 5 execution):** Pass. With durable metadata disabled, the standard remote read path worked; broker fetched metadata from remote storage and returned correct records.

---

## TC-12 — Broker restart does not prevent reading offloaded data

**Title:** Broker restart does not prevent consumers from reading offloaded data.

**Pre-conditions:**
- Topic has offloaded segments; consumers have been reading successfully before restart.

**Steps:**
1. Note consumer positions and optionally perform a read to confirm baseline.
2. Restart the broker (with durable metadata enabled and previously persisted).
3. After broker is up, resume the consumer and read from the same topic/partition, including offloaded segments.
4. Verify that reads complete successfully and return correct records.

**Expected Result:** After restart, consumers can continue to read offloaded data without error; no permanent read failure due to restart.

**Actual Result (from phase 5 execution):** Pass. Consumer resumed after broker restart; reads from offloaded segments succeeded with correct data.

---

## TC-13 — Repeated restart-and-read cycles

**Title:** Repeated restart and read cycles continue to return correct records and system remains stable.

**Pre-conditions:**
- Topic with offloaded segments and persisted metadata; known reference data.

**Steps:**
1. Perform a cold read and verify records against reference data.
2. Restart the broker.
3. After startup, perform the same cold read again and verify records.
4. Repeat steps 2–3 for a defined number of cycles (e.g., 3–5).
5. After each cycle, confirm correct records and no broker crashes or read failures.

**Expected Result:** Each cycle returns correct records; system remains stable across repeated restarts and reads.

**Actual Result (from phase 5 execution):** Pass. Five restart-and-read cycles completed; records matched reference each time; no broker crashes or read failures.

---

## TC-14 — Existing remote object access unchanged

**Title:** Durable metadata changes do not break standard broker-managed remote reads.

**Pre-conditions:**
- Cluster with tiered storage; mix of hot and offloaded segments.
- Test script or harness that performs standard remote reads (with or without durable metadata).

**Steps:**
1. Run existing remote-read workload or test that uses offloaded segments (e.g., benchmark or harness scripts).
2. Verify that reads complete successfully and returned data matches expectations.
3. Run the same workload after enabling durable metadata and persisting metadata; verify again.
4. Compare behavior: no new failures or data inconsistencies introduced by durable metadata.

**Expected Result:** Standard remote object access and broker-managed remote reads continue to work; durable metadata does not break existing behavior.

**Actual Result (from phase 5 execution):** Pass. Existing harness/benchmark run with and without durable metadata showed same success and data; no regression introduced.

---

## Summary Table

| ID     | Title                                                                 | Category                 |
|--------|-----------------------------------------------------------------------|--------------------------|
| TC-01  | Durable metadata persisted for offloaded segment                      | Durable metadata         |
| TC-02  | Persisted metadata location and format                               | Durable metadata         |
| TC-03  | Metadata available across broker restart                             | Broker restart/recovery  |
| TC-04  | Broker reloads durable metadata on startup                           | Broker restart/recovery  |
| TC-05  | Cold read after restart uses local metadata                          | Cold-read workflow       |
| TC-06  | Cold read returns correct records to consumer                        | Cold-read / correctness  |
| TC-07  | Fallback when durable metadata is not found                          | Fallback behavior         |
| TC-08  | Fallback when metadata is invalid or corrupted                       | Fallback behavior         |
| TC-09  | Correctness of fetched data after restart                            | Correctness validation   |
| TC-10  | No unnecessary remote metadata fetch when durable metadata exists    | Cold-read / optimization  |
| TC-11  | Standard remote read when durable metadata disabled                  | Regression               |
| TC-12  | Broker restart does not prevent reading offloaded data               | Regression               |
| TC-13  | Repeated restart-and-read cycles                                     | Regression / stability   |
| TC-14  | Existing remote object access unchanged                              | Regression               |

---

*Document version: 1.0. Phase 5 execution completed 2026-03-14; all test cases passed.*
