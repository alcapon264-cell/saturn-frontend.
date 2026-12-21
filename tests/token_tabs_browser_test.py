# TEST-ONLY browser test of the r704 token tabs (Soon / Graduated / Most holders, junk hidden). Run from the scratch folder with fx.py (the fixture part of run.py) next to it.
# TEST-ONLY fixtures (fake test tokens)
import json, re, sys, threading, http.server, functools, time
exec(open('fx.py').read())
SOON=[mint(i,'S') for i in range(6)]; GRAD=[mint(i,'G') for i in range(5)]; HOLD=[mint(i,'H') for i in range(7)]
for i,m in enumerate(SOON): ALL[m]=3000+i
for i,m in enumerate(GRAD): ALL[m]=3100+i
for i,m in enumerate(HOLD): ALL[m]=3200+i
JUNK=mint(1,'J'); ALL[JUNK]=3300
DELAY={'soon':0}
def h2(route):
    u=route.request.url
    m=re.search(r'/v1/tok/feed\?kind=(soon|grad|holders)',u)
    if m:
        k=m.group(1); now=int(time.time()*1000)
        if k=='soon': L=[{"mint":x,"name":"Soon %d"%i,"symbol":"SN%d"%i,"mcUsd":50000+i*1000,"priceUsd":0.00005,"curve":95-i*6,"buys":5,"sells":1,"born":now-3600e3} for i,x in enumerate(SOON)]
        elif k=='grad': L=[{"mint":x,"gradAt":now-i*300000,"curve":100} for i,x in enumerate(GRAD)]
        else: L=[{"mint":x,"holders":9000-i*1000} for i,x in enumerate(HOLD)]+[{"mint":JUNK,"holders":99999}]
        return route.fulfill(status=200,content_type='application/json',body=json.dumps({"ok":True,"kind":k,"tokens":L}))
    m=re.search(r'dexscreener\.com/tokens/v1/solana/([^?]+)',u)
    if m:
        ids=m.group(1).split(','); out=[]
        for x in ids:
            if x not in ALL: continue
            p=pair(x,ALL[x])
            if x==JUNK: p['marketCapUsd']=None; p['marketCap']=7.4e12; p['fdv']=7.4e12; p['priceChange']['h24']=-100
            out.append(p)
        return route.fulfill(status=200,content_type='application/json',body=json.dumps(out))
    return handle(route)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8770),functools.partial(Q,directory='.'));threading.Thread(target=srv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.route('**/*',h2)
    page=ctx.new_page(); errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    page.add_init_script("window.__TEST_NO_ONB=1;try{sessionStorage.setItem('sat-net','sol');localStorage.setItem('sat-onb-done','1')}catch(e){}")
    page.goto('http://127.0.0.1:8770/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate();location.hash='#/x';setTimeout(()=>location.hash='#/',50)}catch(e){}"); page.wait_for_timeout(6000)
    print('tabs:',page.eval_on_selector_all('#tabs [data-act="tab"]','e=>e.map(b=>b.textContent)'))
    res={}
    for k in ['soon','grad','holders','gainers','followed','hot']:
        page.click('#tabs [data-v="%s"]'%k); t0=time.time()
        page.wait_for_timeout(250); quick=page.evaluate("document.querySelectorAll('#grid [data-go]').length")
        page.wait_for_timeout(1800)
        ids=page.eval_on_selector_all('#grid [data-go]','els=>els.map(e=>e.dataset.go)')
        res[k]=(quick,len(ids),ids[:3])
        page.screenshot(path='/home/claude/out/t704_%s.png'%k)
        if k=='soon': print('soon badges:',page.eval_on_selector_all('#grid .tk2-tag.bc','e=>e.map(x=>x.textContent)')[:6])
    for k,v in res.items(): print(k,v)
    print('soon order ok:',res['soon'][2]==SOON[:3]); print('junk hidden:',JUNK not in page.eval_on_selector_all('#grid [data-go]','e=>e.map(x=>x.dataset.go)'))
    page.click('#tabs [data-v="holders"]'); page.wait_for_timeout(1500)
    hid=page.eval_on_selector_all('#grid [data-go]','els=>els.map(e=>e.dataset.go)'); print('holders order:',hid[:3]==HOLD[:3],'junk in holders:',JUNK in hid)
    print('errors:',errs[:5])
    b.close()
