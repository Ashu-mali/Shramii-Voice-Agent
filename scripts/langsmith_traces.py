"""Create two real LangSmith traces for synthetic calls, optionally create public share links.
No API key is included. Run from project root after setting LANGSMITH_API_KEY."""
import argparse, json, os, tempfile, time, uuid
from pathlib import Path
from dotenv import load_dotenv
from langsmith import Client, tracing_context
from langsmith.run_helpers import trace
from app.models import CallInput
from app.graph import Service
from app.storage import Store

def main():
    load_dotenv()
    parser=argparse.ArgumentParser()
    parser.add_argument("--share",action="store_true",help="Publish trace links containing only synthetic demo data")
    args=parser.parse_args()
    if not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("Set LANGSMITH_API_KEY in .env (do not commit the key).")
    client=Client()
    project=os.getenv("LANGSMITH_PROJECT","shramii-voice-agent")
    samples=[
      ("successful",CallInput(visit_id="V10",keypress="1",reply="Problem: microwave not heating; Landmark: near City Library; Slot: 2 PM–4 PM; Question: What is the inspection fee?")),
      ("failed",CallInput(visit_id="MISSING",keypress="1",reply="Synthetic missing booking test"))
    ]
    ids=[]
    with tempfile.TemporaryDirectory() as root, tracing_context(enabled=True, project_name=project, client=client):
        svc=Service(Store(root=root),"mock")
        for expected,call in samples:
            ident=uuid.uuid4()
            try:
                with trace("Shramii "+expected+" demo",run_type="chain",inputs=call.model_dump(),run_id=ident,client=client,project_name=project,tags=["mock-data",expected]) as rt:
                    result=svc.run(call)
                    rt.end(outputs={"decision":result["decision"],"events":result["events"]})
            except ValueError:
                if expected!="failed": raise
            else:
                if expected=="failed": raise AssertionError("Failure trace did not fail")
            ids.append((expected,ident))
    client.flush()
    rows=[]
    for expected,ident in ids:
        for attempt in range(12):
            try:
                run=client.read_run(ident)
                if run.end_time: break
            except Exception:
                if attempt==11: raise
            time.sleep(2)
        else: raise RuntimeError("Trace not uploaded or completed")
        if bool(run.error)!=(expected=="failed"): raise RuntimeError("Unexpected recorded trace status")
        link=client.share_run(ident) if args.share else client.get_run_url(run=run,project_name=project)
        rows.append({"kind":expected,"run_id":str(ident),"url":link,"status":"failed" if run.error else "successful","public_share":args.share})
    path=Path("docs/langsmith_trace_links.json")
    path.write_text(json.dumps(rows,indent=2),encoding="utf-8")
    print(json.dumps(rows,indent=2))
if __name__=="__main__": main()
