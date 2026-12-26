"""Transactional schedule and durable audit outbox; adapters for local and database mode."""
import os
import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timedelta, timezone
from .models import SLOTS, Decision

ROOT = Path(__file__).resolve().parents[1]
def tomorrow():
    return (datetime.now(timezone(timedelta(hours=5,minutes=30))).date() + timedelta(days=1)).isoformat()

def now():
    return datetime.now(timezone.utc).isoformat()

class Store:
    def __init__(self, mode="local", root=None, postgres_dsn=None, mongo_collection=None):
        self.mode = mode
        self.root = Path(root or ROOT / "runtime")
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.mongo = mongo_collection
        if mode == "database":
            self.dsn = postgres_dsn or os.environ["POSTGRES_DSN"]
            if self.mongo is None:
                from pymongo import MongoClient
                self.mongo_client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=6000)
                self.mongo_client.admin.command("ping")
                self.mongo = self.mongo_client[os.getenv("MONGO_DB", "shramii")]["call_logs"]
            self.mongo.create_index("run_id", unique=True)
            self.mongo.create_index("decision.human_required")
        elif mode != "local":
            raise ValueError("STORAGE_MODE must be local or database")
        with self.tx() as c:
            for stmt in (ROOT / "db" / "schema.sql").read_text(encoding="utf-8").split(";"):
                # The schema has only ordinary SQL statements and comments.
                if stmt.strip(): c.execute(stmt)
            self._seed(c)
    @contextmanager
    def tx(self):
        with self.lock:
            if self.mode == "database":
                import psycopg
                from psycopg.rows import dict_row
                raw = psycopg.connect(self.dsn, row_factory=dict_row)
                try:
                    with raw.transaction():
                        # Serialize scheduling operations across processes, not just threads.
                        raw.execute("SELECT pg_advisory_xact_lock(841722)")
                        yield SQL(raw, True)
                finally: raw.close()
            else:
                raw = sqlite3.connect(self.root / "schedule.sqlite3", timeout=15)
                raw.row_factory = sqlite3.Row
                raw.execute("PRAGMA foreign_keys=ON")
                try:
                    raw.execute("BEGIN IMMEDIATE")
                    yield SQL(raw, False)
                    raw.commit()
                except BaseException:
                    raw.rollback()
                    raise
                finally: raw.close()
    def _seed(self, c):
        if c.one("SELECT id FROM technicians LIMIT 1"): return
        names = ["Aarav", "Isha", "Kabir", "Meera", "Nisha", "Rohan", "Sana", "Vikram", "Anita", "Dev", "Tara", "Neel", "Priya", "Om"]
        for i, name in enumerate(names, 1):
            c.execute("INSERT INTO customers VALUES (?,?,?,0)", (f"C{i:02}", name, "hi" if i==6 else "en"))
        for i, name in enumerate(["Arjun", "Kavita", "Sameer"], 1):
            c.execute("INSERT INTO technicians VALUES (?,?)", (f"T{i}", name))
        positions = [("T1",0),("T1",1),("T1",2),("T1",3),("T2",0),("T2",1),("T2",2),("T3",0),("T3",1),("T3",2)]
        for i, (tech, slot) in enumerate(positions,1):
            c.execute("INSERT INTO visits(id,customer_id,visit_date,technician_id,slot,status) VALUES (?,?,?,?,?,'booked')",
                      (f"V{i:02}", f"C{i:02}", tomorrow(), tech, SLOTS[slot]))
        for i, slot in enumerate((SLOTS[1],SLOTS[0],SLOTS[1],SLOTS[3]), 1):
            c.execute("INSERT INTO waiting_list(id,customer_id,preferred_slot,priority,status,problem,landmark) VALUES (?,?,?,?,'waiting',?,?)",
                      (f"W{i:02}", f"C{i+10:02}", slot, i, ["Refrigerator not cooling","Washer leaking","AC weak airflow","Microwave not heating"][i-1], ["near Central Park","opposite City Library","near Market Road","near Community Hall"][i-1]))
    def visit(self, visit_id):
        with self.tx() as c:
            return c.one("SELECT v.*,c.name AS customer,c.do_not_call,c.language FROM visits v JOIN customers c ON v.customer_id=c.id WHERE v.id=?", (visit_id,))
    def prior(self, run_id, fingerprint=None):
        with self.tx() as c:
            row=c.one("SELECT payload FROM audit_outbox WHERE run_id=?", (run_id,))
        if not row: return None
        doc=json.loads(row["payload"])
        if fingerprint is not None and doc.get("fingerprint")!=fingerprint:
            raise ValueError("request_id already used for a different request")
        return doc
    def record(self, state):
        """Commit decision + booking + call response + outbox atomically."""
        run_id = state["run_id"]
        call = state["call"]
        with self.tx() as c:
            previous=c.one("SELECT payload FROM audit_outbox WHERE run_id=?", (run_id,))
            if previous:
                doc=json.loads(previous["payload"])
                if doc.get("fingerprint")!=state["fingerprint"]: raise ValueError("request_id already used for a different request")
                return doc
            visit = c.one("SELECT v.*,c.do_not_call FROM visits v JOIN customers c ON v.customer_id=c.id WHERE v.id=?", (call["visit_id"],))
            if not visit: raise ValueError("Visit not found")
            d = dict(state["decision"])
            details = state.get("details") or {}
            if visit["do_not_call"] and d["outcome"] not in {"do_not_call","suppressed"}:
                d = Decision(outcome="suppressed",reason="Customer previously opted out; no contact permitted.",human_required=False,message="Call suppressed.").model_dump()
            # An earlier cancellation is not silently reactivated by a later/colliding request.
            if visit["status"]=="cancelled" and d["outcome"] not in {"cancelled","suppressed","do_not_call"}:
                d=Decision(outcome="human_handoff",reason="Visit was already cancelled; manual rebooking is required.",human_required=True,message="A team member will review rebooking.").model_dump()
            outcome=d["outcome"]
            if outcome in {"confirmed","rescheduled"}:
                slot=details.get("preferred_slot")
                choices=c.all("SELECT id FROM technicians ORDER BY CASE WHEN id=? THEN 0 ELSE 1 END,id", (visit["technician_id"],))
                available=next((t["id"] for t in choices if not c.one(
                    "SELECT id FROM visits WHERE visit_date=? AND technician_id=? AND slot=? AND id<>? AND status<>'cancelled'",
                    (visit["visit_date"], t["id"], slot, visit["id"]))),None)
                if available and slot in SLOTS:
                    d.update(technician_id=available,slot=slot)
                    if slot != visit["slot"] or available!=visit["technician_id"]:
                        c.execute("INSERT INTO released_slots VALUES (?,?,?) ON CONFLICT DO NOTHING", (visit["visit_date"],visit["technician_id"],visit["slot"]))
                    if slot != visit["slot"] or available!=visit["technician_id"] or outcome=="rescheduled":
                        d.update(outcome="rescheduled",reason="Requested exact window is available; technician slot reserved.",message="Your visit is rescheduled for "+slot+".")
                    c.execute("UPDATE visits SET technician_id=?,slot=?,status=?,problem=?,landmark=?,preferred_slot=?,reason=? WHERE id=?",
                              (available,slot,d["outcome"],details["appliance_problem"],details["address_landmark"],slot,d["reason"],visit["id"]))
                else:
                    d=Decision(outcome="human_handoff",reason="Requested time window is fully booked; original slot held for human review.",
                               human_required=True,message="That slot is full. A team member will contact you about alternatives.").model_dump()
                    c.execute("UPDATE visits SET status='hold', reason=? WHERE id=?", (d["reason"],visit["id"]))
            elif outcome=="cancelled":
                c.execute("INSERT INTO released_slots VALUES (?,?,?) ON CONFLICT DO NOTHING", (visit["visit_date"],visit["technician_id"],visit["slot"]))
                c.execute("UPDATE visits SET status='cancelled',reason=? WHERE id=?", (d["reason"],visit["id"]))
            elif outcome=="do_not_call":
                c.execute("UPDATE customers SET do_not_call=1 WHERE id=?", (visit["customer_id"],))
                if visit["status"]!="cancelled": c.execute("UPDATE visits SET status='hold',reason=? WHERE id=?", (d["reason"],visit["id"]))
            elif outcome!="suppressed" and visit["status"]!="cancelled":
                c.execute("UPDATE visits SET status='hold',reason=? WHERE id=?", (d["reason"],visit["id"]))
            events=list(state.get("events",[]))
            events.append({"node":"decision","event":d["outcome"],"reason":d["reason"]})
            if d["human_required"]: events.append({"node":"human_handoff","event":"queued","reason":d["reason"]})
            doc={"run_id":run_id,"visit_id":call["visit_id"],"created_at":now(),"fingerprint":state["fingerprint"],
                 "transcript":{"answered":call["answered"],"keypress":call["keypress"],"customer_reply":call["reply"],
                               "menu":state.get("menu"),"follow_up":state.get("follow_up"),"agent_reply":d["message"]},
                 "extracted_json":details or None,"rag":state.get("rag"),"decision":d,"events":events,"handoff":({"status":"queued","priority":"urgent" if details.get("urgent") or "safety hazard" in d["reason"] else "normal","reason":d["reason"]} if d["human_required"] else None)}
            c.execute("INSERT INTO call_responses VALUES (?,?,?,?,?,?,?,?)",
                (run_id,call["visit_id"],call["keypress"],int(call["answered"]),call["reply"],d["outcome"],d["reason"],doc["created_at"]))
            c.execute("INSERT INTO audit_outbox(run_id,payload) VALUES (?,?)",(run_id,json.dumps(doc,ensure_ascii=False)))
        return doc
    def flush(self):
        """Retry-safe Mongo upserts. If Mongo fails, SQL remains durable and pending."""
        with self.tx() as c:
            rows=c.all("SELECT run_id,payload FROM audit_outbox WHERE delivered=0 ORDER BY run_id")
            for row in rows:
                doc=json.loads(row["payload"])
                if self.mode=="database":
                    self.mongo.replace_one({"run_id":doc["run_id"]},doc,upsert=True)
                else:
                    p=self.root / "call_logs.json"
                    docs=json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
                    docs[doc["run_id"]]=doc
                    tmp=p.with_suffix(".tmp")
                    tmp.write_text(json.dumps(docs,ensure_ascii=False,indent=2),encoding="utf-8")
                    tmp.replace(p)
                c.execute("UPDATE audit_outbox SET delivered=1 WHERE run_id=?", (row["run_id"],))
        return len(rows)
    def fill_waiting(self):
        assignments=[]
        with self.tx() as c:
            # Only a genuinely released booking window can be filled; stable priority order.
            freed=c.all("SELECT visit_date,technician_id,slot FROM released_slots ORDER BY visit_date,slot,technician_id")
            for slot in freed:
                params=(slot["visit_date"],slot["technician_id"],slot["slot"])
                if c.one("SELECT id FROM visits WHERE visit_date=? AND technician_id=? AND slot=? AND status<>'cancelled'",params): continue
                w=c.one("SELECT w.* FROM waiting_list w JOIN customers c ON c.id=w.customer_id WHERE w.status='waiting' AND w.preferred_slot=? AND c.do_not_call=0 ORDER BY w.priority,w.id LIMIT 1", (slot["slot"],))
                if not w: continue
                ident="WAIT-"+w["id"]
                reason="Freed matching slot assigned to highest-priority pre-consented waiting customer."
                c.execute("INSERT INTO visits(id,customer_id,visit_date,technician_id,slot,status,reason,problem,landmark,preferred_slot) VALUES (?,?,?,?,?,'waiting_confirmed',?,?,?,?)",
                    (ident,w["customer_id"],*params,reason,w["problem"],w["landmark"],slot["slot"]))
                c.execute("UPDATE waiting_list SET status='assigned',assigned_visit_id=? WHERE id=?",(ident,w["id"]))
                assignments.append({"visit_id":ident,"waiting_id":w["id"],**slot,"reason":reason})
        return assignments
    def snapshot(self):
        with self.tx() as c:
            visits=c.all("SELECT v.*,c.name AS customer,c.do_not_call,t.name AS technician FROM visits v JOIN customers c ON c.id=v.customer_id JOIN technicians t ON t.id=v.technician_id ORDER BY v.technician_id,v.slot,v.id")
            waiting=c.all("SELECT w.*,c.name AS customer FROM waiting_list w JOIN customers c ON c.id=w.customer_id ORDER BY w.priority")
            counts=c.all("SELECT outcome,COUNT(*) AS count FROM call_responses GROUP BY outcome ORDER BY outcome")
            pending=c.one("SELECT COUNT(*) AS count FROM audit_outbox WHERE delivered=0")["count"]
            techs=c.all("SELECT * FROM technicians ORDER BY id")
        return {"mode":self.mode,"date":visits[0]["visit_date"] if visits else tomorrow(),"visits":visits,"waiting":waiting,"counts":counts,
                "pending_audits":pending,"technicians":techs,
                "schedule":[v for v in visits if v["status"] in {"confirmed","rescheduled","waiting_confirmed"}]}
    def audits(self, human_only=False):
        # Query the document database in database mode; local JSON mirrors the same shape.
        if self.mode=="database":
            query={"decision.human_required":True} if human_only else {}
            return list(self.mongo.find(query,{"_id":0}).sort("created_at",-1))
        p=self.root / "call_logs.json"
        with self.lock: docs=list(json.loads(p.read_text(encoding="utf-8")).values()) if p.exists() else []
        return sorted([d for d in docs if not human_only or d["decision"]["human_required"]],key=lambda x:x["created_at"], reverse=True)
    def reset(self):
        with self.tx() as c:
            for table in ["audit_outbox","call_responses","waiting_list","released_slots","visits","customers","technicians"]:
                c.execute("DELETE FROM "+table)
            self._seed(c)
        if self.mode=="database": self.mongo.delete_many({})
        else:
            (self.root/"call_logs.json").unlink(missing_ok=True)

class SQL:
    def __init__(self, conn, pg): self.conn=conn; self.pg=pg
    def execute(self, sql, params=()):
        return self.conn.execute(sql.replace("?", "%s") if self.pg else sql, params)
    def one(self,sql,params=()):
        row=self.execute(sql,params).fetchone()
        return dict(row) if row else None
    def all(self,sql,params=()):
        return [dict(x) for x in self.execute(sql,params).fetchall()]
