"""Run all mock scenarios on a fresh local store and write honest, reproducible evidence."""
import json, tempfile
from pathlib import Path
from app.models import CallInput
from app.storage import Store
from app.graph import Service
from app.rag import answer_question
ROOT=Path(__file__).resolve().parents[1]
def run():
    with tempfile.TemporaryDirectory() as root:
        store=Store(root=root); svc=Service(store,"mock")
        cases=json.loads((ROOT/"data/scenarios.json").read_text(encoding="utf-8"))
        runs=[svc.run(CallInput.model_validate(c)) for c in cases]
        report={"mode":"local SQLite + JSON audit store; deterministic LangChain mock model",
            "cases":[{"case":c["case"],"title":c["title"],"expected":c["expected"],"actual":r["decision"]["outcome"],
                      "passed":r["decision"]["outcome"]==c["expected"],"reason":r["decision"]["reason"],"decision":r["decision"],"extracted_json":r["extracted_json"],"rag":r["rag"]} for c,r in zip(cases,runs)],
            "waiting_assignments":store.fill_waiting(),"dispatch_schedule":store.snapshot()["schedule"],
            "human_review_count":len(store.audits(True)),"document_count":len(store.audits())}
        report["required_passed"]=sum(c["passed"] for c in report["cases"][:8]);report["all_passed"]=all(c["passed"] for c in report["cases"])
        out=ROOT/"docs"
        (out/"acceptance_results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        (out/"sample_mongo_document.json").write_text(json.dumps(runs[5],ensure_ascii=False,indent=2),encoding="utf-8")
        (out/"local_success_run.json").write_text(json.dumps(runs[9],ensure_ascii=False,indent=2),encoding="utf-8")
        try: svc.run(CallInput(visit_id="MISSING",keypress="1",reply="test invalid visit"))
        except ValueError as e:
            (out/"local_failed_run.json").write_text(json.dumps({"status":"error","error":str(e),"visit_id":"MISSING","note":"Local exception evidence, not a LangSmith cloud trace."},indent=2),encoding="utf-8")
        else: raise AssertionError("Expected genuine failed graph")
        print(json.dumps({k:v for k,v in report.items() if k not in {"cases","dispatch_schedule"}},ensure_ascii=False,indent=2))
        assert report["all_passed"] and len(report["waiting_assignments"])==1
if __name__=="__main__": run()
