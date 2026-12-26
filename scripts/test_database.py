"""Real DB integration smoke test using disposable data. Run inside Compose only.
Set DB_SMOKE_ALLOW_RESET=1 to confirm the dedicated mock DB can be reset."""
import json, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from app.storage import Store
from app.graph import Service
from app.models import CallInput
def run(store):
    store.reset()
    svc=Service(store,"mock")
    cases=json.loads((Path(__file__).resolve().parents[1]/"data/scenarios.json").read_text(encoding="utf-8"))
    runs=[svc.run(CallInput.model_validate(c)) for c in cases]
    assert all(r["decision"]["outcome"]==c["expected"] for r,c in zip(runs,cases))
    assert len(store.audits())==10 and len(store.audits(True))==8
    assert all(not r["audit_pending"] for r in runs)
    a=store.fill_waiting()
    assert len(a)==1 and a[0]["waiting_id"]=="W01"
    assert store.fill_waiting()==[]
    snapshot=store.snapshot()
    assert len(snapshot["schedule"])==2
    # Execute the exact supplied reviewer SQL query against PostgreSQL.
    with store.tx() as c:
        rows=c.all((Path(__file__).resolve().parents[1]/"db/tomorrow_schedule.sql").read_text(encoding="utf-8"))
    assert len(rows)==2
    # Prove actual database-level uniqueness, not just application check.
    import psycopg
    try:
        with store.tx() as c:
            v=c.one("SELECT * FROM visits WHERE id='V01'")
            c.execute("INSERT INTO visits(id,customer_id,visit_date,technician_id,slot,status) VALUES (?,?,?,?,?,'confirmed')",("DUP","C11",v["visit_date"],v["technician_id"],v["slot"]))
    except psycopg.errors.UniqueViolation: pass
    else: raise AssertionError("Unique constraint failed")
    return {"cases_passed":len(runs),"mongo_document_count":len(store.audits()),"human_query_count":len(store.audits(True)),"unique_slot_constraint":"passed","waiting_assignment":a,"schedule_query_rows":rows}
if __name__=="__main__":
    if os.getenv("DB_SMOKE_ALLOW_RESET")!="1": raise SystemExit("Set DB_SMOKE_ALLOW_RESET=1 only for the mock database")
    print(json.dumps(run(Store("database")),ensure_ascii=False,indent=2))
