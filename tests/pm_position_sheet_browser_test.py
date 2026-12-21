# TEST-ONLY: Polymarket position rows on a trader profile open the trades sheet (r708). Fake test trader and markets.
import json, re, threading, http.server, functools, time
exec(open('fx.py').read())
A='0x'+'ab'*20; now=int(time.time())
PM={"ok":True,"venue":"polymarket","addr":A,"balance":120.5,"balanceFrom":"value","openPnl":-4.9,
 "positions":[{"title":"Lions vs. Vikings","icon":None,"outcome":"Lions","asset":"123456789","size":100,"avg":0.54,"cur":0.44,"value":44,"cost":54,"pnl":-10,"pct":-18.5}],
 "stats":{"trades":1,"closes":1,"wins":1,"winRate":100,"realized":12.3,"curve":[],"recent":[{"title":"Old market","outcome":"No","avg":0.3,"pnl":12.3,"at":now-86400}],"covers":"x"},
 "trades":[{"title":"Lions vs. Vikings","outcome":"Lions","side":"buy","usd":27,"size":50,"px":0.54,"at":now-3000},{"title":"Lions vs. Vikings","outcome":"Lions","side":"buy","usd":27,"size":50,"px":0.54,"at":now-2000},
           {"title":"Old market","outcome":"No","side":"buy","usd":30,"size":100,"px":0.3,"at":now-90000},{"title":"Old market","outcome":"No","side":"redeem","usd":42.3,"size":100,"px":None,"at":now-86400}],"at":now}
def h2(route):
    u=route.request.url
    if '/v1/pulse/trader' in u:
        body=PM if 'venue=pm' in u else {"ok":True,"venue":"hyperliquid","addr":A,"balance":0,"positions":[],"stats":None}
        return route.fulfill(status=200,content_type='application/json',body=json.dumps(body))
    return handle(route)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8774),functools.partial(Q,directory='.'));threading.Thread(target=srv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.route('**/*',h2)
    page=ctx.new_page(); errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    page.add_init_script("window.__TEST_NO_ONB=1;try{localStorage.setItem('sat-onb-done','1')}catch(e){}")
    page.goto('http://127.0.0.1:8774/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate()}catch(e){};location.hash='#/u/%s'"%A); page.wait_for_timeout(5000)
    rows=page.eval_on_selector_all('.prf.tr3 .tr3-ro','e=>e.map(r=>[r.dataset.k,(r.querySelector(".tr3-m b")||{}).textContent])'); print('rows:',rows)
    for want in ['xLions vs. VikingsLions','xcOld market']:
        if want.startswith('xc'):
            try: page.click('[data-tr3o="0"]',timeout=3000); page.wait_for_timeout(800)
            except Exception as e: print('no Closed tab',e)
        r=page.query_selector('.prf.tr3 .tr3-ro[data-k^="%s"]'%want)
        if not r:
            # closed rows may sit under another filter/tab
            print('row not on screen:',want); continue
        r.scroll_into_view_if_needed(); r.click(); page.wait_for_timeout(900)
        info=page.evaluate("(()=>{const s=document.getElementById('t5-sh');if(!s)return null;return {h:s.querySelector('h2').textContent,sub:s.querySelector('.t5sb').textContent,sum:[...s.querySelectorAll('.t5sm>div')].map(d=>d.textContent),rows:[...s.querySelectorAll('.t5r')].map(r=>r.textContent.replace(/\\s+/g,' ').trim())}})()")
        print(json.dumps(info,ensure_ascii=False)); page.screenshot(path='/home/claude/out/pm_sheet_%s.png'%('open' if want.startswith('xL') else 'closed'))
        page.evaluate("document.querySelector('#t5-sh .t5d')&&document.querySelector('#t5-sh .t5d').click()"); page.wait_for_timeout(500)
    print('errors',errs[:3])
    b.close()
