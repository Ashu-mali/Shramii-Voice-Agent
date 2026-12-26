# Three-minute demo narration

## 1. Repair visit operations (12s)
This is the Shramii repair visit simulator. Ten mock visits, three technicians and four waiting customers start in a confirmation workspace. No real calls are placed.

## 2. Three-agent graph (15s)
LangGraph controls calling, details and decision. Confirmation or rescheduling collects details with LangChain and a typed JSON parser. A conditional human handoff handles uncertainty.

## 3. Invalid keypad input (15s)
The call agent records the wrong key and repeats the menu. The appointment stays on hold. No answer is also recorded, without dispatching a technician.

## 4. Urgent Hindi reply (16s)
The detail agent accepts Hindi or English and extracts a problem, landmark and exact preferred window. Here, a burning smell triggers urgent human review, overriding confirmation.

## 5. Grounded FAQ (15s)
The small FAQ and price list provide source backed responses. A customer asking for total repair cost gets a clear abstention and human handoff, because diagnosis is required.

## 6. Eight required cases (18s)
The full batch shows ten passing scenario checks, including no answer, conflicting confirmation, vague time, full slot, urgent safety issue, unknown cost and permanent do not call preference.

## 7. Technician schedule (18s)
The decision agent preserves uncertain visits as holds. One cancellation releases a matching slot to Tara, the highest priority pre-consented waiting customer. A unique active slot constraint prevents double booking.

## 8. Confirmed answer with citation (14s)
A normal confirmation records the microwave issue, landmark and exact window. The inspection fee answer includes the source identifier. The structured JSON is visible in the execution panel.

## 9. Human-review queue (15s)
The audit screen filters cases sent to a human. Each saved document contains the transcript, extracted data, decision, reason and events. Urgent cases have priority.

## 10. Database validation (14s)
PostgreSQL transactions and the unique index were verified against an actual server. Mongo document upserts were tested with an emulator. The supplied Docker smoke test verifies both real services.

## 11. Integration design (15s)
The integration design shows signed callbacks, idempotent event ingestion, queued calls, database transactions and audit retry. Production telephony and booking platform integration are proposed, not implemented.

## 12. Submission evidence (13s)
Thirty two automated tests passed. Ten bilingual training examples are included. The LangSmith script generates genuine successful and failed cloud traces with the candidate's own key.