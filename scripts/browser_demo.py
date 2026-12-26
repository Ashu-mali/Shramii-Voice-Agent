"""Optional browser evidence: pip install playwright; playwright install chromium."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
FRAME=Path(os.getenv("DEMO_FRAMES","runtime/frames"));FRAME.mkdir(parents=True,exist_ok=True)
URL=os.getenv("DEMO_URL","http://127.0.0.1:8085")
with sync_playwright() as p:
 opts={"args":["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"]}
 if os.getenv("CHROMIUM_PATH"): opts.update(executable_path=os.environ["CHROMIUM_PATH"],args=opts["args"]+["--single-process","--no-zygote"])
 browser=p.chromium.launch(**opts)
 page=browser.new_page(viewport={"width":1380,"height":950},device_scale_factor=1)
 errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
 page.on("dialog",lambda dialog:dialog.accept())
 page.goto(URL,wait_until="networkidle")
 page.wait_for_function("document.querySelectorAll('#scenario option').length === 10 && !document.getElementById('all').disabled")
 page.locator("#reset").click();page.wait_for_function("!document.getElementById('run').disabled")
 page.screenshot(path=str(FRAME/"01_initial.png"))
 page.locator("#run").click();page.wait_for_function("document.querySelector('#result').textContent.includes('Invalid menu key')")
 page.screenshot(path=str(FRAME/"02_invalid.png"))
 page.locator("#scenario").select_option("5");page.locator("#run").click();page.wait_for_function("document.querySelector('#result').textContent.includes('URGENT')")
 page.screenshot(path=str(FRAME/"03_urgent.png"))
 page.locator("#scenario").select_option("6");page.locator("#run").click();page.wait_for_function("document.querySelector('#result').textContent.includes('No verified FAQ')")
 page.screenshot(path=str(FRAME/"04_unknown.png"))
 page.locator("#reset").click();page.wait_for_function("!document.getElementById('all').disabled")
 page.locator("#all").click();page.wait_for_function("document.querySelectorAll('#caseRows .pill').length === 30 && document.querySelector('#caseRows').textContent.match(/PASS/g)?.length===10 && !document.getElementById('all').disabled")
 page.screenshot(path=str(FRAME/"05_batch.png"))
 page.locator("#caseRows").scroll_into_view_if_needed();page.screenshot(path=str(FRAME/"06_cases.png"))
 page.locator("[data-tab=schedule]").click();page.evaluate("window.scrollTo(0,0)");assert "Tara" in page.locator("#dispatch").inner_text()
 page.screenshot(path=str(FRAME/"07_schedule.png"))
 page.locator("#dispatch").scroll_into_view_if_needed();page.screenshot(path=str(FRAME/"08_dispatch.png"))
 page.locator("[data-tab=audit]").click();page.evaluate("window.scrollTo(0,0)");page.locator("#humanOnly").check();page.wait_for_function("document.querySelectorAll('#auditRows tr').length === 8")
 page.screenshot(path=str(FRAME/"09_audit.png"))
 page.locator("#auditRows button").first.click();page.locator("#auditJson").scroll_into_view_if_needed();page.screenshot(path=str(FRAME/"10_json.png"))
 assert not errors, errors
 print("Browser smoke: dashboard, invalid key, urgency, unknown FAQ, all 10 cases, dispatch and human audit verified.")
 browser.close()
