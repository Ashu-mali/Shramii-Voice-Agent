"""Assemble a 3-minute captioned walkthrough from actual UI screenshots.
Requires Pillow, FFmpeg (libx264 + flite), and rendered PDF diagram PNGs.
Render diagrams using pdftoppm -scale-to 1500 -png docs/Design_Diagrams.pdf runtime/design/page.
Linux fonts are used; the finished video is included, so regeneration is optional.
No real customer data, music, synthetic benchmark or cloud trace is shown.
"""
import json, os, subprocess, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
project=Path(__file__).resolve().parents[1]
frames=Path(os.getenv("DEMO_FRAMES",str(project/"docs/screenshots")))
design=Path(os.getenv("DEMO_DIAGRAM_FRAMES",str(project/"runtime/design")))
out=Path(os.getenv("DEMO_BUILD_DIR",str(project/"runtime/video_build"))); out.mkdir(parents=True,exist_ok=True)
fontdir=Path("/usr/share/fonts/truetype/artifacts/inter")
def font(size,bold=False):
    candidates=list(fontdir.glob("*Bold*.ttf")) if bold else list(fontdir.glob("*Regular*.ttf"))
    return ImageFont.truetype(str(candidates[0]) if candidates else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",size)
F=font(26); FB=font(32,True); FS=font(21); FH=font(40,True); FM=font(22,True)
def wrap(draw,txt,x,y,maxwidth,ft,fill,leading=9):
    lines=[]; line=""
    for word in txt.split():
        attempt=(line+" "+word).strip()
        if draw.textlength(attempt,font=ft)>maxwidth and line:
            lines.append(line);line=word
        else: line=attempt
    if line: lines.append(line)
    for l in lines:
        draw.text((x,y),l,font=ft,fill=fill);y+=ft.size+leading
    return y
def evidence_image():
    img=Image.new("RGB",(1380,950),"#f4f7f6");d=ImageDraw.Draw(img)
    d.text((55,40),"Database evidence",font=font(48,True),fill="#153731")
    d.text((55,108),"Actual PostgreSQL 16.2 + MongoDB emulator check",font=font(28),fill="#536b64")
    r=json.loads((project/"docs/postgres_adapter_evidence.json").read_text())
    rows=[("Scenarios passed",str(r["cases_passed"])+" / 10"),("Active slot unique index","PASS — duplicate rejected"),("Document upserts (emulator)",str(r["mongo_document_count"])),("Human query (emulator)",str(r["human_query_count"]))]
    for i,(name,value) in enumerate(rows):
        y=174+i*86;d.rounded_rectangle((55,y,1325,y+70),radius=13,fill="#fff",outline="#d7e5df",width=2)
        d.text((80,y+19),name,font=font(29),fill="#284540");d.text((685,y+19),value,font=font(29,True),fill="#116454")
    d.text((55,556),"Dispatch SQL result",font=font(35,True),fill="#163631")
    d.rounded_rectangle((55,618,1325,817),radius=13,fill="#fff",outline="#d7e5df",width=2)
    for i,row in enumerate(r["schedule_query_rows"]):
        d.text((80,646+i*75),f'{row["technician"]}  |  {row["slot"]}  |  {row["customer"]}  |  {row["status"]}',font=font(26),fill="#163631")
    wrap(d,"Full Docker-backed MongoDB smoke test is supplied but must still be run with a real MongoDB server.",55,855,1250,font(25), "#7d571c")
    img.save(out/"db_evidence.png")
def closing_image():
    img=Image.new("RGB",(1380,950),"#f4f7f6");d=ImageDraw.Draw(img)
    d.text((55,48),"Submission package",font=font(48,True),fill="#153731")
    d.text((55,115),"Verified evidence and remaining account-specific step",font=font(27),fill="#536b64")
    cards=[("32 tests passed","Automated local regression suite"),("8 / 8 required · 10 / 10 total","Actual deterministic scenario checks"),("10 Hindi / English JSONL examples","Schema-validated labelled training samples"),("LangSmith trace script","Creates genuine success and failure links with your API key")]
    for i,(a,b) in enumerate(cards):
        y=186+i*163;d.rounded_rectangle((55,y,1325,y+141),radius=15,fill="#fff",outline="#d7e5df",width=2)
        d.text((84,y+23),a,font=font(35,True),fill="#116454");d.text((84,y+79),b,font=font(26),fill="#536b64")
    d.text((55,874),"No real customer calls. No invented trace or accuracy claim.",font=font(26,True),fill="#153731")
    img.save(out/"closing.png")
evidence_image();closing_image()
scenes=[
 (12,frames/"01_initial.png","Repair visit operations","Ten mock visits, three technicians and four waiting customers.","This is the Shramii repair visit simulator. Ten mock visits, three technicians and four waiting customers start in a confirmation workspace. No real calls are placed."),
 (15,design/"page-1.png","Three-agent graph","Calling routes to structured details, grounded FAQ and a transactional decision.","LangGraph controls calling, details and decision. Confirmation or rescheduling collects details with LangChain and a typed JSON parser. A conditional human handoff handles uncertainty."),
 (15,frames/"02_invalid.png","Invalid keypad input","Pressing seven triggers a repeat prompt and preserves the booking as a hold.","The call agent records the wrong key and repeats the menu. The appointment stays on hold. No answer is also recorded, without dispatching a technician."),
 (16,frames/"03_urgent.png","Urgent Hindi reply","Safety risk detected in Hindi; the graph routes to urgent human review.","The detail agent accepts Hindi or English and extracts a problem, landmark and exact preferred window. Here, a burning smell triggers urgent human review, overriding confirmation."),
 (15,frames/"04_unknown.png","Grounded FAQ","Unknown repair cost is not invented. The system abstains and hands off.","The small FAQ and price list provide source backed responses. A customer asking for total repair cost gets a clear abstention and human handoff, because diagnosis is required."),
 (18,frames/"06_cases.png","Eight required cases","All eight assessment cases pass, plus cancellation and confirmation.","The full batch shows ten passing scenario checks, including no answer, conflicting confirmation, vague time, full slot, urgent safety issue, unknown cost and permanent do not call preference."),
 (18,frames/"07_schedule.png","Technician schedule","Holds protect reserved windows. Only confirmed and reassigned bookings are dispatchable.","The decision agent preserves uncertain visits as holds. One cancellation releases a matching slot to Tara, the highest priority pre-consented waiting customer. A unique active slot constraint prevents double booking."),
 (14,frames/"05_batch.png","Confirmed answer with citation","A complete request receives an exact booking window and a grounded inspection-fee answer.","A normal confirmation records the microwave issue, landmark and exact window. The inspection fee answer includes the source identifier. The structured JSON is visible in the execution panel."),
 (15,frames/"09_audit.png","Human-review queue","View stored transcripts, JSON and one-line decisions, filtered to human handoffs.","The audit screen filters cases sent to a human. Each saved document contains the transcript, extracted data, decision, reason and events. Urgent cases have priority."),
 (14,out/"db_evidence.png","Database validation","Actual PostgreSQL verified; Mongo document adapter checked with an emulator.","PostgreSQL transactions and the unique index were verified against an actual server. Mongo document upserts were tested with an emulator. The supplied Docker smoke test verifies both real services."),
 (15,design/"page-2.png","Integration design","Proposed signed telephony webhooks, event queue, API, stores and failure handling.","The integration design shows signed callbacks, idempotent event ingestion, queued calls, database transactions and audit retry. Production telephony and booking platform integration are proposed, not implemented."),
 (13,out/"closing.png","Submission evidence","Regression results, labelled examples and a genuine LangSmith trace-generation script.","Thirty two automated tests passed. Ten bilingual training examples are included. The LangSmith script generates genuine successful and failed cloud traces with the candidate's own key.")
]
assert sum(s[0] for s in scenes)==180
clips=[]
for i,(seconds,source,title,caption,narration) in enumerate(scenes,1):
    img=Image.new("RGB",(1920,1080),"#112d2a");d=ImageDraw.Draw(img)
    d.text((42,25),"SHRAMII  /  VOICE AGENT DEMO",font=FM,fill="#BFE8D6")
    d.text((1810,26),f"{i:02d}/12",font=FS,fill="#BFE8D6")
    screenshot=Image.open(source).convert("RGB")
    screenshot.thumbnail((1330,968),Image.Resampling.LANCZOS)
    x=42+(1330-screenshot.width)//2;y=70+(968-screenshot.height)//2
    img.paste(screenshot,(x,y))
    d.rounded_rectangle((1395,72,1876,1039),radius=23,fill="#204740")
    yy=wrap(d,title,1431,116,410,FH,"#FFFFFF",14)
    d.line((1431,yy+14,1839,yy+14),fill="#6EA990",width=3)
    yy=wrap(d,caption,1431,yy+50,409,FB,"#DDF4E5",12)
    yy+=30
    yy=wrap(d,narration,1431,yy,410,F,"#E5F1EA",9)
    if yy>982: raise ValueError(f"Scene {i} caption overflow y={yy}")
    d.text((1431,997),"Synthetic narration • mock data",font=FS,fill="#BFE8D6")
    d.rectangle((42,1055,1876,1063),fill="#345a50")
    d.rectangle((42,1055,42+int(1834*i/12),1063),fill="#73D8AE")
    pic=out/f"frame{i:02}.png";img.save(pic)
    txt=out/f"voice{i:02}.txt";txt.write_text(narration,encoding="ascii")
    wav=out/f"voice{i:02}.wav"
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","lavfi","-i",f"flite=textfile={txt}:voice=slt",str(wav)],check=True)
    dur=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(wav)]))
    tempo=max(1.0,dur/(seconds-0.60))
    if tempo>1.75: raise ValueError(f"Scene {i} speech too long {dur}")
    clip=out/f"clip{i:02}.mp4"
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-loop","1","-framerate","15","-i",str(pic),"-i",str(wav),
      "-af",f"atempo={tempo:.3f},apad","-t",str(seconds),"-r","15","-c:v","libx264","-preset","ultrafast","-tune","stillimage","-crf","25","-pix_fmt","yuv420p","-threads","2","-c:a","aac","-ar","44100","-b:a","96k",str(clip)],check=True)
    clips.append(clip);print(f"Scene {i}: {seconds}s, speech {dur:.1f}s",flush=True)
listfile=out/"concat.txt";listfile.write_text("".join(f"file '{p}'\n" for p in clips))
subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(listfile),"-c","copy","-movflags","+faststart",str(project/"docs/demo.mp4")],check=True)
(project/"docs/DEMO_NARRATION.md").write_text("# Three-minute demo narration\n\n"+ "\n\n".join(f"## {i}. {s[2]} ({s[0]}s)\n{s[4]}" for i,s in enumerate(scenes,1)),encoding="utf-8")
print("Video finished:",project/"docs/demo.mp4")
