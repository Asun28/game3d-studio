from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys
p=Path(sys.argv[1]).resolve(); exe=str(Path(sys.argv[2]).resolve())
assert len(list(p.parent.iterdir()))==1
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=exe,headless=True,args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
 c=browser.new_context(offline=True);page=c.new_page(); errors=[];external=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:external.append(r.url) if not r.url.startswith('file:') else None)
 page.goto(p.as_uri());page.wait_for_function('typeof window.pixel==="function"')
 def green(x):return page.evaluate(f'pixel({x},50)')[1]>240
 assert green(40) and not green(120)
 page.keyboard.press('ArrowRight')
 assert green(120) and not green(40)
 page.keyboard.press('KeyR')
 assert green(40) and not green(120)
 page.keyboard.press('ArrowRight');page.reload();page.wait_for_function('typeof window.pixel==="function"')
 assert green(40) and not green(120)
 assert not errors and not external
 print(json.dumps({'browser':browser.version,'file_bytes':p.stat().st_size,'external_requests':len(external),'errors':len(errors),'checks':'initial,input,reset,reload','mode':'offline software WebGL'}))
 browser.close()
