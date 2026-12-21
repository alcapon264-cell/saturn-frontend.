import json, threading, http.server, functools
exec(open('fx.py').read())
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8771),functools.partial(Q,directory='.'));threading.Thread(target=srv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.route('**/*',handle)
    page=ctx.new_page(); errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    page.add_init_script("window.__TEST_NO_ONB=1;try{localStorage.setItem('sat-onb-done','1')}catch(e){}")
    page.goto('http://127.0.0.1:8771/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate()}catch(e){};location.hash='#/settings'"); page.wait_for_timeout(1500)
    st=lambda: page.evaluate("[window.setSub||'', Math.round(scrollY), (document.querySelector('#app h1,#app h2')||{}).textContent]")
    page.evaluate("scrollTo(0,400)"); page.wait_for_timeout(200); y0=st(); print('main before:',y0)
    page.click('[data-setsub="prefs"]'); page.wait_for_timeout(400); print('opened prefs:',st())
    page.evaluate("scrollTo(0,700)"); page.wait_for_timeout(200); y1=st(); print('prefs scrolled:',y1)
    for sub in ['fee','quick','applock']:
        page.hover('[data-setsub="%s"]'%sub); page.wait_for_timeout(150); yt=st()
        page.click('[data-setsub="%s"]'%sub); page.wait_for_timeout(400); print('opened',sub,'tapped at',yt[1])
        page.click('#app [data-setsub=""]'); page.wait_for_timeout(700); r=st(); print('back ->',r, 'OK' if r[0]=='prefs' and abs(r[1]-yt[1])<5 else 'FAIL')
    page.screenshot(path='/home/claude/out/setback.png')
    page.click('#app [data-setsub=""]'); page.wait_for_timeout(700); r=st(); print('back from prefs ->',r,'OK' if r[0]=='' and abs(r[1]-y0[1])<5 else 'FAIL')
    print('errors',errs[:3])
    b.close()
