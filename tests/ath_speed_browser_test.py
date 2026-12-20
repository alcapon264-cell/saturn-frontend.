# TEST-ONLY: measures ms from opening a token page to the ATH appearing (new token with no daily candles yet / stored ATH / prefetched). Fixtures only.
import json,sys,re,time,urllib.parse
exec(open('run.py').read().split("res={}")[0])
MODE=sys.argv[1]  # new | stored
TOKN=POOLS['trending_pools'][3]; PAIR=None
def handle3(route):
    u=route.request.url
    if '/api/ath' in u:
        q=urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
        if MODE=='new': return route.fulfill(status=404,content_type='application/json',body='{"ok":false,"error":"no_history"}')
        time.sleep(0.25)
        return route.fulfill(status=200,content_type='application/json',body=json.dumps({"ok":True,"athUsd":0.02,"full":True,"cached":True}))
    m=re.search(r'/pools/([^/]+)/ohlcv/(day|minute|hour)',u) or re.search(r'p=%2Fnetworks%2Fsolana%2Fpools%2F([^%]+)%2Fohlcv%2F(day|minute|hour)',u)
    if m:
        tf=m.group(2)
        if tf=='day' and MODE=='new': return route.fulfill(status=200,content_type='application/json',body='{"data":{"attributes":{"ohlcv_list":[]}}}')
        now=int(time.time()); step={'minute':60,'hour':3600,'day':86400}[tf]
        L=[[now-(30-i)*step, 0.004,0.0045+i*0.0001,0.0039,0.004+i*0.00005,10] for i in range(30)]
        return route.fulfill(status=200,content_type='application/json',body=json.dumps({"data":{"attributes":{"ohlcv_list":L[::-1]}}}))
    return handle(route)
def measure(page,prefetch):
    page.goto('http://127.0.0.1:8765/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate();location.hash='#/x';setTimeout(()=>location.hash='#/',50)}catch(e){}"); page.wait_for_timeout(6000 if prefetch else 3000)
    tok=TOKN
    if prefetch:
        k=page.evaluate("()=>Object.keys(JSON.parse(localStorage.getItem('sat-ath2')||'{}'))[0]||null")
        if k: tok=k.split(':')[1]
    t0=page.evaluate("()=>{window.__t0=performance.now();location.hash='#/token/%s';return 1}"%tok)
    page.wait_for_function("()=>{const h=document.querySelector('#th2 .th2-id');if(h&&!window.__th)window.__th=performance.now();const a=document.getElementById('ath');if(a&&!window.__t1)window.__t1=performance.now();return !!a}",timeout=90000,polling=20)
    return page.evaluate("()=>({ms:Math.round(window.__t1-window.__t0),headerMs:Math.round(window.__th-window.__t0),text:document.getElementById('ath').innerText.replace(/\\n/g,' | ')})")
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True); ctx.route('**/*',handle3)
    page=ctx.new_page(); page.add_init_script("window.__TEST_NO_ONB=1;try{sessionStorage.setItem('sat-net','sol')}catch(e){}")
    if len(sys.argv)>2:
        page.goto('http://127.0.0.1:8765/index.html#/'); page.wait_for_timeout(2500)
        page.evaluate("try{onbEvaluate();location.hash='#/x';setTimeout(()=>location.hash='#/',50)}catch(e){}"); page.wait_for_timeout(3000)
        page.evaluate("location.hash='#/token/%s'"%TOKN); page.wait_for_timeout(12000)
        print(page.evaluate("()=>{let c=null;try{c=CanvasSChart.candles()}catch(e){c=String(e)};const s=SatATH.state(S.cur);return JSON.stringify({cur:!!S.cur,id:S.cur&&S.cur.id.slice(0,5),price:S.cur&&S.cur.price,mint:typeof CanvasSChart!=='undefined'&&CanvasSChart.mint&&CanvasSChart.mint.slice(0,5),n:Array.isArray(c)?c.length:c,first:Array.isArray(c)&&c[0],s:{p:s&&s.p,none:s&&s.none,chartHi:s&&s.chartHi},row:!!document.querySelector('#th2 .th2-id'),hist:Object.keys(CanvasSChart.hist||{})})}"))
        b.close(); srv.shutdown(); sys.exit()
    try: r=measure(page,MODE=='stored')
    except Exception as e: r={'error':str(e)[:120]}
    print(json.dumps({'mode':MODE,**r}))
    b.close()
srv.shutdown()
