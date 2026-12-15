# Offline results | 15 December 2026

| Run | Seconds | Discovered | Executed | PASS | FAIL | EXPECTED FAILURE — KNOWN ISSUE | SKIPPED | BLOCKED |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 11:48:04 IST | 17.08 | 77 | 76 | 70 | 3 | 3 | 1 | 0 |
| 11:48:23 IST | 17.62 | 77 | 76 | 70 | 3 | 3 | 1 | 0 |

Both completed with exit code 1. See [case outcomes](outcomes.json) and [environment](ENVIRONMENT_BASELINE.md). Cases include grouped assertions and syntax checks. Earlier development runs exposed a shared temporary directory collision between test children. The PowerShell fixtures now use a separate subdirectory. No production fix was made.

- FAIL single_fact and fact_read. Protected storage accepted a synthetic note, but the user-facing recall string contained System.Object[] instead of the note after both one and thirty writes.
- FAIL fact_count. A 31st addition was not refused as required. On Windows PowerShell 5.1, the decoded array was observed as a single nested item. Talk.ps1 Read-Facts and Get-Reply wrap and serialize the collection. This finding qualifies Phase 1.1's source-only count check. The 251-character rejection passed.
- XFAIL-AUD-01 preview_write. Quiet preview persisted a synthetic note before approval.
- XFAIL-AUD-02 worker_deadline. A simulated pipe entered a blocking read and required the external three-second deadline.
- XFAIL-AUD-04 test_interrupted. The notification exception left .showing and the next scan skipped it, reproducing Phase 1.1.
- SKIPPED test_cancel_reminder. No cancellation API found.

These runs expand Phase 1.1's limited checks and confirm the history caps. They do not repeat every acoustic or process-level experiment. Live behavior is [NOT TESTED](MANUAL_TEST_CHECKLIST.md).
