# Shramii Repair Visit Voice Agent

A local-first AI agent simulator for a home-appliance repair service. It confirms visits, extracts Hindi/English customer details, answers a grounded FAQ, safely decides the technician schedule and records human handoffs.

**Assignment by Shramii | Candidate: Ashvini Sanjaykumar Mali**

> Mock customers only. This is a text/DTMF simulation permitted by the assignment. It places no actual calls and uses no personal data. Telephony integration is designed, not implemented.

## Features and verified results

- Ten original appointments, three technicians, four pre-consented waiting customers; four two-hour windows.
- Actual LangGraph StateGraph: calling → details → optional FAQ retrieval → decision → conditional human handoff → finish.
- LangChain prompt, runnable model call and Pydantic output parser. Offline deterministic mock mode needs no key; optional real local Ollama LLM mode.
- RAG: small authored FAQ and price list; lexical retrieval with source IDs, extractive grounded answer and abstention.
- PostgreSQL transaction + unique index prevents duplicate active technician slots. MongoDB stores transcripts, validated JSON, decisions and handoff events. SQL outbox retries failed audit writes.
- FastAPI + responsive browser console; local fallback (SQLite/JSON) explicitly labeled.
- **32 automated tests passed, 8/8 required scenarios and 10/10 total scenarios passed** in local mock mode. On 26 December 2026 the candidate ran the actual Docker-backed PostgreSQL 16 + MongoDB 7 verification: **32/32 tests passed, 10/10 scenarios passed, 10 MongoDB documents persisted, 8 human-review records returned, the duplicate active-slot constraint rejected a collision, and one waiting customer was assigned.** [Database verification output](docs/real_database_results.json).

## Assessment evidence

- [Three-minute demo video](docs/demo.mp4) (captured in local simulation before the later successful real-database verification).
- [Agent flow and integration design](docs/Design_Diagrams.pdf).
- [Detailed test results](docs/TEST_RESULTS.md) and [real database verification](docs/real_database_results.json).
- [Successful LangSmith trace](https://smith.langchain.com/public/f85c83d6-1467-4cf6-bf7f-299720c7210b/r): confirmed visit and grounded inspection fee.
- [Failed LangSmith trace](https://smith.langchain.com/public/13ca7ba8-4fe5-46c4-8f53-daaffde79b31/r): intentionally missing booking; genuine failed execution.
- [10 bilingual JSONL examples](data/training_examples.jsonl).

## Quick start — use Docker for the assessment

Requirements: Docker Desktop running in Linux-container mode, Docker Compose, internet for images/packages. No paid API required.

Windows Command Prompt (adjust the path to the extracted folder):

~~~cmd
cd /d D:\ShramiiVoiceAgent
powershell -ExecutionPolicy Bypass -File .\Setup.ps1
docker compose ps
~~~

Open **http://localhost:8085**. The top-right status must say **PostgreSQL + MongoDB · MOCK**. API documentation: http://localhost:8085/docs.

Other operating systems:

~~~sh
cp .env.example .env
docker compose up -d --build --wait --wait-timeout 180
docker compose ps
~~~

If port 8085 is occupied, set APP_PORT=8086 in .env and recreate. Stop with docker compose down (preserves named database volumes).

### No-Docker alternative — local simulation only

Python 3.11 or 3.12 installed. In Windows CMD:

~~~cmd
powershell -ExecutionPolicy Bypass -File .\Start-Local.ps1
~~~

Or create a virtual environment, install requirements.txt, and run python -m uvicorn app.main:app --host 127.0.0.1 --port 8085. Local mode uses SQLite and an atomic JSON file, intentionally not a substitute for demonstrating the required real PostgreSQL/MongoDB services.

## Demo

1. Click Reset mock data (only synthetic data is deleted).
2. Choose any mandatory case; edit the keypad input and Hindi/English response.
3. Click Run call. Inspect graph stages, decision, extracted JSON and source-cited FAQ answer.
4. Reset, click Run 10-call demo. The test table shows all eight required cases and two positive paths.
5. Open Technician schedule: eight uncertain appointments held, one cancelled window reassigned to the highest-priority compatible waiting customer, and one original visit confirmed. Only the two ready slots are dispatchable.
6. Open Audit & handoff, filter human review, click View JSON to see a saved document.

Positive reschedule: reset and choose V09, key 3, reply "Problem: fridge leaking; Landmark: near station; Slot: 4 PM–6 PM". Click Fill released slots in the schedule. A free time is reserved and the original slot releases.

## Project layout

~~~text
app/
  graph.py         LangGraph state and conditional nodes
  extraction.py    LangChain prompt, mock/Ollama model, Pydantic parser
  rag.py           FAQ retrieval + extractive answer with citation
  storage.py       PostgreSQL/SQLite, MongoDB/JSON, outbox
  models.py        typed inputs, extracted details, decisions
  main.py          FastAPI routes
  static/          web console
data/
  scenarios.json              8 required + 2 additional cases
  faq.json                    synthetic FAQ and inspection price
  training_examples.jsonl     10 bilingual labelled examples
db/
  schema.sql                  relational schema and unique constraint
  tomorrow_schedule.sql       reviewer SQL query
  mongo_queries.js            document + handoff query
scripts/
  acceptance.py, test_database.py, langsmith_traces.py, browser_demo.py
docs/
  Design_Diagrams.pdf, TEST_RESULTS.md, INTERVIEW_GUIDE.md
  demo.mp4, acceptance results and sample audit evidence
tests/
  test_system.py
~~~

## Agent flow and design

[Flow and integration diagrams](docs/Design_Diagrams.pdf)

1. Calling agent records every attempt. A prior opt-out suppresses new calls. No answer and invalid keys hold the booking; cancellation releases the slot. Confirmation/reschedule branches collect details.
2. Detail agent uses LangChain and Pydantic. Missing values remain null. Urgent safety keywords, opt-out and contradictory statements override model guesses. Ambiguous time or technical failures go to review.
3. FAQ retrieval matches relevant phrases from the authored corpus. FAQ-02 states the mock inspection fee is ₹299; the repair total is unknown. Extractive generation quotes evidence, includes source IDs and escalates unknown questions.
4. Decision agent checks availability in a transaction. Confirmed slots are dispatchable; uncertain slots are held, not dispatched. Cancellation and reschedule release capacity, and matching pre-consented waiting customers are assigned by stable priority.
5. Human handoff is a queue for a real person, not fake human approval. The review flag, priority and reason are saved and queryable.
6. Call + booking + outbox commit atomically. MongoDB upserts by unique run ID. On failure, pending outbox rows are replayed with POST /api/audits/retry.

### Why PostgreSQL?

Customers, visits, technicians and waiting list have relationships, constraints and consistency requirements. Visits is also the final schedule source of truth (no second schedule copy to diverge); released_slots tracks capacity. The partial unique index on (visit_date, technician_id, slot) WHERE status <> 'cancelled' prevents double booking even if the Python availability check is bypassed. An advisory transaction lock serializes the small mock workload across processes. A production deployment would use narrower locks and proper calendar types.

### Why MongoDB?

The variable nested transcript, structured extraction, FAQ citations, agent events, decision and handoff details fit naturally in a document. New metadata can be added without changing a relational schema. The unique run ID enables retry-safe upserts. The relational outbox gives eventual consistency, not a distributed atomic transaction.

### Show required database evidence

Run the 10-call demo in database mode first.

PostgreSQL schedule query, Windows CMD:

~~~cmd
type db\tomorrow_schedule.sql | docker compose exec -T postgres psql -U shramii -d shramii
~~~

PowerShell: Get-Content db/tomorrow_schedule.sql | docker compose exec -T postgres psql -U shramii -d shramii. The query uses tomorrow's IST date, joins technicians and customers, and selects dispatchable visits.

MongoDB saved document and human cases:

~~~cmd
docker compose exec mongo mongosh -u shramii -p shramii_local_demo --authenticationDatabase admin shramii
~~~

In mongosh (use your configured password if different):

~~~javascript
db.call_logs.findOne({}, {_id: 0})
db.call_logs.find({"decision.human_required": true},
  {_id: 0, visit_id: 1, "decision.reason": 1, "handoff.priority": 1})
~~~

The Audit & handoff view performs the same Mongo filter in database mode. A saved synthetic document is included in docs/sample_mongo_document.json.

## LangSmith — two real traces

Create a free LangSmith account and API key at https://smith.langchain.com/. Keep it private. In your local .env:

~~~ini
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_actual_key_here
LANGSMITH_PROJECT=shramii-voice-agent
~~~

Do not commit the key. Only mock data is traced. Recreate the app:

~~~cmd
docker compose up -d --force-recreate app
docker compose exec -T app python -m scripts.langsmith_traces --share
docker compose cp app:/app/docs/langsmith_trace_links.json docs/langsmith_trace_links.json
~~~

The script creates and reads a successful confirmation (including FAQ and validated details) and an actual failed graph execution (missing booking). It verifies each recorded status and prints share URLs. --share deliberately publishes mock-only traces; omit it for private URLs. Local development: python -m scripts.langsmith_traces --share reads .env. The generated cloud links are included in [langsmith_trace_links.json](docs/langsmith_trace_links.json). The earlier local JSON evidence is separate from those cloud traces. To regenerate traces, use your own key.

## Optional real local model

Default offline mode is deterministic and intentionally conservative, not a trained LLM. To test real extraction with Ollama:

~~~cmd
ollama pull qwen2.5:3b
~~~

Set MODEL_MODE=ollama, OLLAMA_MODEL=qwen2.5:3b and OLLAMA_URL=http://host.docker.internal:11434 in .env for Docker, then recreate app. For local mode set OLLAMA_URL=http://127.0.0.1:11434 and environment variables before running uvicorn. Schema validation, explicit slot guards and safety flags still apply. Generation failure routes to human. Real Ollama mode was not benchmarked here.

## Tests

~~~cmd
docker compose exec -T app python -m pytest -q
docker compose exec -T app python -m scripts.acceptance
docker compose exec -T -e DB_SMOKE_ALLOW_RESET=1 app python -m scripts.test_database
~~~

On Windows you can instead run powershell -ExecutionPolicy Bypass -File .\Verify.ps1 to execute the local tests and DB smoke and save docs/real_database_results.json. The database smoke command resets the dedicated mock database, runs all ten scenarios, queries MongoDB documents and the PostgreSQL schedule, and demands a real uniqueness violation on a duplicated slot. Do not run against a real customer database. The first two commands also work locally with python -m pytest -q and python -m scripts.acceptance. GitHub Actions runs local tests and the Docker-backed smoke test.

## Scope and assumptions

Actual telephone calls/speech-to-text, production login/roles, automatic follow-up timers, customer notifications and external booking platform integration are intentionally out of scope, as the brief permits text simulation and integration design only. Mock extraction handles bounded phrases, labels and explicit windows; a real model or human is needed for less structured language. Waiting list customers are assumed pre-consented for a listed window; real deployment must confirm them. Only mock data should ever be used here.

## Submission checklist

- [x] Code, setup, architecture and review guide
- [x] 8 required + 2 extra test cases and results
- [x] 10 labelled bilingual JSONL examples
- [x] Flow and one-page integration design
- [x] Three-minute captioned demo video of the running simulator
- [x] Real Docker database verification on candidate's computer
- [x] Two real LangSmith trace links generated and shared
- [ ] Publish repository and submit repo, video and trace links
