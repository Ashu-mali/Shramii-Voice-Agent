# 20-minute technical review

**Opening (40 seconds)**

This is a mock repair-visit simulator. LangGraph coordinates three logical agents: calling, detail extraction and decision. It records every call response, extracts Hindi/English customer details with LangChain and Pydantic, answers only from an authored FAQ, and schedules confirmed visits without double-booking a technician. Unclear, urgent and opt-out cases go to human review. PostgreSQL is the schedule source of truth, and MongoDB stores nested call evidence.

## Demonstrate (5 minutes)

Reset mock data. Show invalid key, no answer, burning smell, unknown repair cost and opt-out. Run all 10 fixtures, inspect test table. Show the schedule and waiting-list assignment. Open human-only audit and view JSON. Run SQL and MongoDB queries. Show genuine LangSmith links once generated.

## Common follow-up questions

**Why LangGraph instead of one prompt?** Explicit state and conditional transitions. It skips detail collection for cancellation and routes unknown questions or urgent issues to review. State contains the call, extracted details, FAQ result, decision, run ID and events.

**Does it use real voice?** The assignment allows text simulation. Keypresses represent DTMF and text represents the transcript. It never contacts actual customers. Telephony adapters, speech recognition and webhooks are integration design.

**Is mock mode a real LLM?** No. The deterministic runnable is a conservative substitute. LangChain still runs prompt → model runnable → typed JSON parser. Optional Ollama makes a real model call with JSON schema and same validation. I do not claim untested language accuracy.

**How does Hindi work?** UTF-8 text, common Hindi safety phrases, labelled problem/landmark and Hindi slot patterns. Ten JSONL examples have both languages. No claim of full language coverage or speech recognition.

**Why RAG?** Retrieve a relevant source from the authored FAQ and price list, quote its content with citation. If no source matches, abstain and handoff. Lexical retrieval is suitable for five curated entries; a larger corpus would need embeddings and retrieval evaluation.

**Why PostgreSQL/MongoDB?** PostgreSQL ensures relationships, transactions and unique technician windows. MongoDB stores variable nested evidence. Outbox handles audit delivery failures.

**How is double booking prevented?** Transaction checks current availability; a PostgreSQL advisory transaction lock serializes scheduling in this small demo. The partial unique index rejects duplicate active slot keys independently. Held slots cannot be reassigned. Cancellation/reschedule releases capacity.

**What is idempotency?** A request ID maps to one recorded call; payload fingerprints detect conflicting reuse. Mongo upserts by run_id. Duplicate calls return the previous outcome instead of repeating updates.

**Why no answer = hold?** Business goal is avoiding unavailable homes. Booking is reserved but not dispatchable; human can clarify or retry.

**What if press 1 then not home?** Contradiction invalidates confirmation. Preserve original hold and request review, don't silently dispatch.

**What if do not call again?** Persist opt-out, suppress new calls and hold booking for non-phone review. A real platform propagates opt-outs to telephony.

**Waiting list assumption?** Four mock customers are pre-consented for specified windows with problem and landmark stored. Matching released capacity is assigned in priority order; no hold is overwritten. Real customers must confirm consent before dispatch.

**Why no repair price?** It depends on diagnosis, parts and labour. Only mock inspection fee is known; no invented total.

**What if services fail?** Model extraction failure routes to review. SQL rolls back a failed transaction; Mongo delivery is retryable from a durable outbox. External design proposes signature verification, deduplication and dead-letter handling.

**Test results?** 32 automated tests, 8/8 required and 10/10 total deterministic scenarios passed. The candidate subsequently ran real Docker PostgreSQL + MongoDB smoke successfully: 10 documents, 8 human cases, unique-slot constraint passed and one waiting assignment. Local tests do not prove real speech or LLM accuracy.

**Failed LangSmith trace?** A missing booking raises a genuine graph exception, recorded as failed. Business handoff/refusal is a successful execution, not a technical error. Script creates real links using your own key; local JSON is not a cloud trace.

**Personal contribution?** Be truthful: AI tools assisted with development. Explain what you personally ran, configured, verified, understood and modified. Don't claim manual authorship of every line.

## Key code locations

- app/graph.py: state graph and conditional edges.
- app/extraction.py: prompt, mock or Ollama model, Pydantic schema.
- app/rag.py: retrieval and citation-grounded response.
- app/storage.py: transaction, outbox, queries and waiting list.
- db/schema.sql: partial unique index.
- tests/test_system.py: behavioural and failure tests.
