"""Generate the two-page assignment diagram (flow + one-page integration design)."""
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from pathlib import Path
import math

P=Path(__file__).resolve().parents[1]/"docs/Design_Diagrams.pdf"
W,H=landscape(A4)
c=canvas.Canvas(str(P),pagesize=(W,H))
c.setTitle("Shramii — Agent Flow and Integration Design")
c.setAuthor("Ashvini Sanjaykumar Mali")
INK="#163631"; GREEN="#116454"; MUTED="#5D746F"; LINE="#CADAD4"; PALE="#E5F3EA"; AMBER="#FFF1DA"; BG="#F7FAF8"
def color(x): return HexColor(x)
def text(x,y,s,size=10,bold=False,col=INK):
    c.setFillColor(color(col)); c.setFont("Helvetica-Bold" if bold else "Helvetica", size);c.drawString(x,y,s)
def wrap(x,y,s,maxw,size=9,leading=12,col=MUTED,bold=False):
    font="Helvetica-Bold" if bold else "Helvetica"
    for line in simpleSplit(s,font,size,maxw):
        text(x,y,line,size,bold,col);y-=leading
    return y
def card(x,y,w,h,title,body,fill="#FFFFFF",accent=GREEN):
    c.setFillColor(color(fill));c.setStrokeColor(color(LINE));c.roundRect(x,y,w,h,9,stroke=1,fill=1)
    c.setFillColor(color(accent));c.roundRect(x+9,y+h-24,4,13,2,stroke=0,fill=1)
    text(x+20,y+h-21,title,11,True)
    wrap(x+12,y+h-39,body,w-24,9,11.5)
def arrow(x1,y1,x2,y2,lab=None):
    c.setStrokeColor(color(GREEN));c.setFillColor(color(GREEN));c.setLineWidth(1.5);c.line(x1,y1,x2,y2)
    a=math.atan2(y2-y1,x2-x1);p=c.beginPath();p.moveTo(x2,y2);p.lineTo(x2-7*math.cos(a-.42),y2-7*math.sin(a-.42));p.lineTo(x2-7*math.cos(a+.42),y2-7*math.sin(a+.42));p.close();c.drawPath(p,fill=1,stroke=0)
    if lab: text((x1+x2)/2-20,(y1+y2)/2+6,lab,8,False,GREEN)
def header(title,sub,page):
    c.setFillColor(color(BG));c.rect(0,0,W,H,stroke=0,fill=1)
    c.setFillColor(color(GREEN));c.roundRect(28,H-65,38,38,8,stroke=0,fill=1);text(39,H-54,"S",25,True,"#FFFFFF")
    text(80,H-40,title,25,True)
    text(82,H-58,sub,10,False,MUTED)
    c.setStrokeColor(color(LINE));c.line(28,H-78,W-28,H-78)
    c.line(28,36,W-28,36)
    text(28,21,"SHRAMII INTERNSHIP ASSIGNMENT  |  MOCK DATA ONLY",8,True,MUTED)
    text(W-148,21,f"{page} / 2  •  Ashvini Mali",8,False,MUTED)

header("Agent flow", "Actual LangGraph state machine  /  conditional paths and durable decisions",1)
# Primary flow across top row
card(28,402,153,94,"Calling agent","Menu + answered flag + keypress. Prior opt-out prevents contact.",PALE)
card(218,402,163,94,"Detail agent","LangChain prompt + model runnable + Pydantic JSON validation.",PALE)
card(418,402,157,94,"FAQ / RAG","Retrieve approved FAQ or price evidence; cite or abstain.",PALE)
card(612,402,200,94,"Decision agent","Check intent, safety and exact slot. Commit visit, call + outbox transaction.",PALE)
arrow(181,449,218,449);arrow(381,449,418,449);arrow(575,449,612,449)
text(187,460,"1 / 3",8,True,GREEN);text(384,460,"question",8,True,GREEN)
# Bypass straight elbow, visually distinct
c.setStrokeColor(color(GREEN));c.setLineWidth(1.2);c.setDash(3,3);c.line(104,402,104,377);c.line(104,377,712,377);c.setDash();arrow(712,377,712,402)
text(119,365,"2 = cancel; no answer / wrong key / opt-out bypass detail extraction",9,False,GREEN)
# detail -> decision if no question
c.setStrokeColor(color(GREEN));c.setLineWidth(1.1);c.line(300,496,300,507);c.line(300,507,712,507);arrow(712,507,712,496);text(424,510,"no question / urgent",8,False,GREEN)
# Conditional branch after decision; the handoff and direct route converge at finish.
card(28,230,240,100,"Decision outcomes","Confirm / move available slot; cancel releases capacity. Opt-out persists. All decisions store a one-line reason.")
card(301,230,240,100,"Human handoff","Unclear / conflicting reply, full slot, safety concern, unknown FAQ or unanswered call. Hold slot; no dispatch.",AMBER,"#B77720")
card(574,230,238,100,"Audit delivery / finish","Outbox -> MongoDB upsert by run_id. Pending delivery stays retryable. Record nested evidence and decision reason.")
# Direct path to finish and review branch.
arrow(712,402,712,330)
c.setStrokeColor(color(GREEN));c.line(421,348,712,348);arrow(421,348,421,330)
text(450,351,"review required",8,True,GREEN)
text(720,361,"direct",8,True,GREEN)
arrow(541,280,574,280)
# Context cards are annotations, not extra graph nodes.
card(28,66,240,113,"State carried through graph","Call input + visit + run ID + extracted JSON + FAQ citations + decision + events. Terminal path always writes a reason.")
card(301,66,240,113,"Schedule constraints","PostgreSQL unique active (date, technician, window) index; advisory transaction lock; release ledger and priority waiting list.")
card(574,66,238,113,"Human-review evidence","Mongo query on decision.human_required. Urgent priority and opt-out persisted. Human resolves outside this simulator.")
c.showPage()

header("Integration design", "ONE-PAGE DESIGN  /  proposed booking-platform and voice integration; not implemented",2)
# architecture block
card(28,397,170,95,"Booking platform","Tomorrow's visit + customer consent. REST booking data and available slots.")
card(224,397,174,95,"Voice provider (design)","Outbound calls to consenting numbers. DTMF / STT. Signed status and transcript webhooks.")
card(424,397,184,95,"API gateway + queue","Verify signature; dedupe event_id; enqueue. Worker sends normalized CallInput to graph.")
card(634,397,178,95,"Agent service","POST /api/calls; LangGraph; POST /api/fill-waiting; human task when unresolved.",PALE)
arrow(198,444,224,444);arrow(398,444,424,444);arrow(608,444,634,444)
card(28,249,240,109,"PostgreSQL (implemented)","customers, visits, technicians, waiting_list, released_slots, call_responses, audit_outbox. Unique active slot key; transaction; visit status is schedule.")
card(301,249,240,109,"MongoDB (implemented)","call_logs: run_id, transcript, extracted_json, RAG citations, decision, events, handoff priority. Unique run_id and human_required index.")
card(574,249,238,109,"Human review + dispatch","GET /api/audits?human=true; GET /api/workspace. Reviewer portal resolves held cases; confirmed-only dispatch to booking platform (proposed).",AMBER,"#B77720")
c.setStrokeColor(color(GREEN));c.line(148,377,723,377);arrow(723,397,723,377);arrow(148,377,148,358);arrow(421,377,421,358);arrow(693,377,693,358)
# interfaces and failure handling
card(28,70,240,134,"API / webhook contracts","Proposed GET /bookings?date=tomorrow and POST /webhooks/telephony with event_id, visit_id, answered, keypress, transcript. Return 202 after durable queue; callback signed with HMAC.")
card(301,70,240,134,"Failure handling","Timeout -> bounded backoff, then dead-letter queue; never retry opt-out. Invalid / unclear -> human. DB failure -> rollback; Mongo outage -> retry SQL outbox. Idempotency: run_id + fingerprint.")
card(574,70,238,134,"Operations and privacy","Synthetic data only; production: TLS, authenticated APIs, tenant access, consent, deletion/retention, redacted trace data, alerts and reconciliation of failed events.")
c.showPage();c.save()
print(P)
