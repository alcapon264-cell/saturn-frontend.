# TEST-ONLY: back returns to the same scroll spot (r706), real page with fixture market data
import json, threading, http.server, functools
exec(open('fx.py').read())
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8772),functools.partial(Q,directory='.'));threading.Thread(target=srv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.route('**/*',handle)
    page=ctx.new_page(); errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    page.add_init_script("window.__TEST_NO_ONB=1;try{sessionStorage.setItem('sat-net','sol');localStorage.setItem('sat-onb-done','1')}catch(e){}")
    page.goto('http://127.0.0.1:8772/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate();location.hash='#/x';setTimeout(()=>location.hash='#/',50)}catch(e){}"); page.wait_for_timeout(6000)
    page.click('#tabs [data-v="gainers"]'); page.wait_for_timeout(1500)
    y=lambda: page.evaluate("Math.round(scrollY)")
    res=[]
    for how in ['phone back','app link back']:
        page.evaluate("scrollTo(0,2400)"); page.wait_for_timeout(500); y0=y()
        tid=page.evaluate("(()=>{const r=[...document.querySelectorAll('#grid [data-go]')].find(e=>{const b=e.getBoundingClientRect();return b.top>200&&b.top<600});return r&&r.dataset.go})()")
        page.evaluate("location.hash='#/token/'+%s"%json.dumps(tid)); page.wait_for_timeout(1500); yt=y()
        if how=='phone back': page.go_back()
        else: page.evaluate("location.hash='#/'")
        page.wait_for_timeout(2000); y1=y()
        vis=page.evaluate("(()=>{const r=document.querySelector('#grid [data-go=\"%s\"]');if(!r)return null;const b=r.getBoundingClientRect();return Math.round(b.top)})()"%tid)
        res.append((how,y0,yt,y1,vis)); print(how,': list at',y0,'| token page at',yt,'| after back',y1,'| tapped row now at',vis,'px', 'OK' if abs(y1-y0)<5 else 'FAIL')
    # new page still opens at top
    page.evaluate("scrollTo(0,900)"); page.wait_for_timeout(300); page.evaluate("location.hash='#/settings'"); page.wait_for_timeout(800); print('new page opens at top:',y()==0)
    print('errors',errs[:3])
    b.close()
