# TEST-ONLY: Pulse row taps (r707). Rows are built by the app's own socItem() from fake test trades.
import json, threading, http.server, functools, time
exec(open('fx.py').read())
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8773),functools.partial(Q,directory='.'));threading.Thread(target=srv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
W=mint(5,'W'); M=POOLS['trending_pools'][3]; now=int(time.time())
TOK=json.dumps({"signature":mint(1,'S')+mint(2,'S'),"mint":M,"wallet":W,"side":"buy","time":now-60,"solAmt":2.5,"mcAt":83860000})
PERP=json.dumps({"signature":"xperp1","kind":"perp","time":now-120,"side":"buy","who":W,"name":"Rapid Comet","sym":"BTC","usd":50000,"px":45930,"sz":1,"lev":20,"act":"Open Long","room":mint(9,'R')})
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.route('**/*',handle)
    page=ctx.new_page(); errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    page.add_init_script("window.__TEST_NO_ONB=1;try{localStorage.setItem('sat-onb-done','1')}catch(e){}")
    page.goto('http://127.0.0.1:8773/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate()}catch(e){};location.hash='#/social'"); page.wait_for_timeout(2500)
    def setup(tr):
        page.evaluate("location.hash!=='#/social'&&(location.hash='#/social')"); page.wait_for_timeout(900)
        page.evaluate("document.querySelectorAll('.q2-td,.q2-card,.p2-sh,.q2-pf').forEach(e=>e.remove());document.body.className=document.body.className.replace(/\\S*open\\S*/g,'')")
        page.evaluate("tr=>{const f=document.getElementById('soc-feed');f.innerHTML=window.socItem(tr);window.__sock=f.innerHTML}",json.loads(tr)); page.wait_for_timeout(200)
    def state():
        return page.evaluate("[location.hash.slice(0,12), !!document.querySelector('.q2-td'), !!document.querySelector('.q2-card,.q2-pc,[class*=q2-card]'), !!document.querySelector('.p2-sh,.sf-sheet')]")
    for name,tr in [('token row',TOK),('perp row',PERP)]:
        for part,sel,pos in [('empty space','.q2r',{'x':330,'y':6}),('time','.q2-tm',None),('amount text','.q2-am',None),('coin name','.q2-l2>b',None),('name','.q2-nm',None),('comments','.q2-cn',None)]:
            setup(tr)
            try:
                if pos: page.click('#soc-feed '+sel,position=pos,timeout=3000)
                else: page.click('#soc-feed '+sel,timeout=3000)
            except Exception as e: print(name,part,'(not present)'); continue
            page.wait_for_timeout(600); h,td,card,sh=state()
            what='token/coin page' if h.startswith('#/token') or h.startswith('#/perps') else 'profile' if h.startswith('#/u/') else 'comments' if td else 'P&L card' if card else 'sheet' if sh else 'nothing'
            if td and part!='comments': what='comments/trade screen'
            print(f'{name:10} | {part:12} -> {what}   ({h})')
    print('errors',errs[:3])
    b.close()
