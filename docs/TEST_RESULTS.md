# Evaluation evidence

| Case | Input | Observed outcome | Reason |
|---|---|---|---|
| 1 | Press 7 | retry + handoff | Invalid menu input; replay menu, hold visit. |
| 2 | No answer | no_answer + handoff | Hold booking; no dispatch without confirmation. |
| 3 | Press 1, then not home | human_handoff | Follow-up contradicts original confirmation. |
| 4 | After lunch, maybe | human_handoff | Exact two-hour window and details missing. |
| 5 | 11 AM–1 PM, all full | human_handoff | No technician available; original slot held. |
| 6 | Burning smell (Hindi) | urgent human_handoff | Potential hazard; safety overrides booking. |
| 7 | Repair cost? | human_handoff | Missing verified FAQ evidence; no invented price. |
| 8 | Do not call again | do_not_call + handoff | Persist opt-out and suppress later calls. |
| 9 | Press 2 | cancelled | Release slot; waiting customer W01 gets matching window. |
| 10 | Press 1, complete details, inspection fee? | confirmed | Validated details, exact FAQ-02 price. |

## Measured in delivery environment

- **32/32 pytest tests passed** (one upstream Starlette deprecation warning).
- **8/8 required cases, 10/10 total** local acceptance checks.
- Actual **PostgreSQL 16.2** integration exercised 10 scenarios, schedule query, waiting assignment, duplicate-slot unique constraint and outbox writes. MongoDB adapter used **mongomock** in this environment; query/upsert verified against an emulator, not an actual MongoDB server. See postgres_adapter_evidence.json.
- Browser smoke: actual simulator, invalid key, urgency, unknown FAQ, all cases, dispatch and human review verified. See browser_smoke.txt.
- Output samples: acceptance_results.json, sample_mongo_document.json, local_success_run.json and local_failed_run.json.
- Other tests: reschedule, concurrent competing bookings, opt-out replay, idempotency, outbox recovery, extraction errors, Hindi extraction, FAQ abstention and API endpoints.

## External verification

On 26 December 2026 the candidate ran Verify.ps1 on Docker Desktop with PostgreSQL 16 and MongoDB 7: all three services reported healthy, **32 tests passed in 3.02 seconds, 10 cases passed, 10 Mongo documents saved, 8 human-review results returned, duplicate slot protection passed, and one waiting assignment was recorded**. See [real_database_results.json](real_database_results.json), transcribed from the candidate's terminal output (display encoding normalized).

Two real LangSmith executions were generated and shared from the candidate's account: [successful](https://smith.langchain.com/public/f85c83d6-1467-4cf6-bf7f-299720c7210b/r), [failed](https://smith.langchain.com/public/13ca7ba8-4fe5-46c4-8f53-daaffde79b31/r). See [trace metadata](langsmith_trace_links.json). The older local evidence is not a cloud trace. Real Ollama was not benchmarked. These deterministic scenario regressions do not measure speech recognition, general model accuracy or production throughput. The earlier video correctly identifies its local simulation and emulator check; the subsequent real database evidence supersedes that verification limitation.
