"""LangGraph state machine: calling -> optional details/RAG -> decision -> handoff/finish."""
import hashlib
import json
import os
import uuid
from typing import TypedDict, NotRequired
from langgraph.graph import StateGraph, START, END
from langsmith import traceable
from .models import CallInput, Decision, MENU, QUESTION
from .extraction import extract_details, flags
from .rag import answer_question
from .storage import Store

class State(TypedDict):
    call: dict
    run_id: str
    fingerprint: str
    events: list[dict]
    visit: NotRequired[dict]
    menu: NotRequired[str | None]
    follow_up: NotRequired[str]
    route: NotRequired[str]
    details: NotRequired[dict]
    rag: NotRequired[dict]
    decision: NotRequired[dict]
    document: NotRequired[dict]
    audit_pending: NotRequired[bool]
    handoff: NotRequired[dict]

def event(state,node,kind,**extra):
    return state["events"]+[{"node":node,"event":kind,**extra}]

def make_decision(outcome, reason, message, human=False):
    return Decision(outcome=outcome,reason=reason,message=message,human_required=human).model_dump()

def build_graph(store: Store, mode="mock"):
    def calling(state: State):
        call=state["call"]
        visit=store.visit(call["visit_id"])
        if not visit: raise ValueError("Visit not found")
        if visit["do_not_call"]: route="suppressed"
        elif not call["answered"]: route="no_answer"
        elif flags(call["reply"])["do_not_call"]: route="do_not_call"
        elif flags(call["reply"])["urgent"]: route="details"  # urgency even on invalid menu selection
        elif call["keypress"]=="2": route="cancelled"
        elif call["keypress"] in {"1","3"}: route="details"
        else: route="retry"
        return {"visit":visit,"route":route,"menu":None if route=="suppressed" else MENU,
                "events":event(state,"calling",route,keypress=call["keypress"],answered=call["answered"])}
    def detail(state: State):
        call=state["call"]
        try:
            details=extract_details(call["reply"],call["keypress"] or "",mode)
        except Exception:
            # Fail closed. A model/network failure must not cause a booking.
            return {"route":"extraction_failed","follow_up":QUESTION,
                    "events":event(state,"details","extraction_failed")}
        return {"details":details.model_dump(),"follow_up":QUESTION,"events":event(state,"details","structured_output_validated")}
    def rag(state: State):
        result=answer_question(state["details"]["question"])
        return {"rag":result,"events":event(state,"rag","grounded" if result["found"] else "abstained",citations=result["citations"])}
    def decide(state: State):
        route=state["route"]
        d=state.get("details",{})
        answer=state.get("rag")
        raw=flags(state["call"]["reply"])
        if route=="suppressed": dec=make_decision("suppressed","Customer previously opted out; no contact allowed.","No call placed.")
        elif route=="no_answer": dec=make_decision("no_answer","No answer; original slot held and no dispatch until confirmed.","No answer recorded. A human may arrange a retry.",True)
        elif route=="do_not_call" or d.get("do_not_call"): dec=make_decision("do_not_call","Opt-out recorded permanently; visit held for non-phone follow-up.","Understood. We will not call you again.",True)
        elif raw["urgent"] or d.get("urgent"): dec=make_decision("human_handoff","Potential appliance safety hazard; urgent human review before dispatch.",
             "Please stop using the appliance and keep away if unsafe. Our team will review urgently.",True)
        elif route=="cancelled": dec=make_decision("cancelled","Customer selected cancellation; slot released.","Your visit has been cancelled.")
        elif route=="retry": dec=make_decision("retry","Invalid menu key; repeat menu, hold visit pending a valid response.","Invalid choice. "+MENU,True)
        elif route=="extraction_failed": dec=make_decision("human_handoff","Structured extraction failed; no booking change made.","A human will review your details.",True)
        elif answer and not answer["found"]: dec=make_decision("human_handoff","No verified FAQ/price evidence for the question.",answer["answer"],True)
        elif d.get("intent") in {"unavailable","cancel","unclear"}: dec=make_decision("human_handoff","Follow-up conflicts with or does not establish the menu choice; original slot held.","A human will clarify your visit.",True)
        elif not all(d.get(k) for k in ("appliance_problem","address_landmark","preferred_slot")):
            dec=make_decision("human_handoff","Required problem, landmark or exact time window missing/ambiguous.","Please clarify the appliance problem, landmark and an exact time window.",True)
        else:
            outcome="rescheduled" if state["call"]["keypress"]=="3" else "confirmed"
            dec=make_decision(outcome,"Complete structured details and explicit time window.","Your visit is confirmed.")
        if answer and answer["found"]:
            dec["message"]+=" "+answer["answer"]+" ["+", ".join(answer["citations"])+"]"
        doc=store.record({**state,"decision":dec})
        # Storage may change tentative success to handoff on slot collision.
        return {"decision":doc["decision"],"document":doc,"events":doc["events"]}
    def handoff(state: State):
        # The durable handoff queue is the Mongo decision.human_required flag,
        # committed via SQL outbox; this explicit graph node exposes the routing.
        return {"handoff":{"status":"queued","priority":"urgent" if flags(state["call"]["reply"])["urgent"] or (state.get("details") or {}).get("urgent") else "normal",
                           "reason":state["decision"]["reason"]}}
    def finish(state: State):
        try:
            store.flush()
            return {"audit_pending":False}
        except Exception:
            # Durable SQL outbox can be replayed via the audit retry endpoint.
            return {"audit_pending":True}
    g=StateGraph(State)
    g.add_node("calling",calling)
    g.add_node("details",detail)
    g.add_node("rag",rag)
    g.add_node("decision",decide)
    g.add_node("human_handoff",handoff)
    g.add_node("finish",finish)
    g.add_edge(START,"calling")
    g.add_conditional_edges("calling",lambda s:"details" if s["route"]=="details" else "decision",{"details":"details","decision":"decision"})
    g.add_conditional_edges("details",lambda s:"rag" if s.get("details",{}).get("question") and not s.get("details",{}).get("urgent") and not s.get("details",{}).get("do_not_call") else "decision",{"rag":"rag","decision":"decision"})
    g.add_edge("rag","decision")
    g.add_conditional_edges("decision",lambda s:"human_handoff" if s["decision"]["human_required"] else "finish",{"human_handoff":"human_handoff","finish":"finish"})
    g.add_edge("human_handoff","finish")
    g.add_edge("finish",END)
    return g.compile()

class Service:
    def __init__(self,store,mode=None):
        self.store=store
        self.mode=mode or os.getenv("MODEL_MODE","mock")
        self.graph=build_graph(store,self.mode)

    @traceable(name="Shramii repair confirmation",run_type="chain",process_inputs=lambda inputs: {k:v for k,v in inputs.items() if k!="self"})
    def run(self, call: CallInput):
        run_id=call.request_id or str(uuid.uuid4())
        fingerprint=hashlib.sha256(json.dumps(call.model_dump(exclude={"request_id"}),sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        prior=self.store.prior(run_id,fingerprint)
        if prior:
            try:
                self.store.flush()
                pending=False
            except Exception: pending=True
            return {**prior,"audit_pending":pending,"replayed":True}
        result=self.graph.invoke({"call":call.model_dump(),"run_id":run_id,"fingerprint":fingerprint,"events":[]},
                                 config={"run_name":"Repair visit agent graph","tags":["mock-data",self.mode]})
        return {**result["document"],"audit_pending":result["audit_pending"],"handoff":result["document"].get("handoff"),"replayed":False}
