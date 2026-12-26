from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from .models import CallInput, BatchInput
from .graph import Service
from .storage import Store
from .rag import answer_question

ROOT=Path(__file__).resolve().parents[1]
def create_app(store=None, mode=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.service=Service(store or Store(os.getenv("STORAGE_MODE","local")),mode)
        yield
    app=FastAPI(title="Shramii Voice Agent",version="1.0.0",lifespan=lifespan)
    def service(): return app.state.service
    @app.get("/api/health")
    def health():
        return {"status":"ok","storage":service().store.mode,"model":service().mode}
    @app.get("/api/workspace")
    def workspace(): return {**service().store.snapshot(),"model":service().mode}
    @app.get("/api/scenarios")
    def scenarios(): return json.loads((ROOT/"data/scenarios.json").read_text(encoding="utf-8"))
    @app.post("/api/calls")
    def call(q:CallInput):
        try: return service().run(q)
        except ValueError as e: raise HTTPException(409 if "request_id" in str(e) else 404, str(e))
    @app.post("/api/batch")
    def batch(q:BatchInput):
        try:
            runs=[service().run(call) for call in q.calls]
            waiting=service().store.fill_waiting() if q.fill_waiting else []
            return {"runs":runs,"waiting_assignments":waiting,"workspace":service().store.snapshot()}
        except ValueError as e: raise HTTPException(409 if "request_id" in str(e) else 404,str(e))
    @app.post("/api/fill-waiting")
    def fill(): return service().store.fill_waiting()
    @app.get("/api/audits")
    def audits(human:bool=False): return service().store.audits(human)
    @app.post("/api/audits/retry")
    def retry(): return {"delivered":service().store.flush()}
    @app.get("/api/faq")
    def faq(q:str): return answer_question(q[:500])
    @app.post("/api/reset")
    def reset():
        # Demo-only mock data reset; never expose as a production endpoint.
        service().store.reset()
        return service().store.snapshot()
    @app.get("/")
    def index(): return FileResponse(ROOT/"app/static/index.html")
    app.mount("/static",StaticFiles(directory=ROOT/"app/static"),name="static")
    return app

app=create_app()
