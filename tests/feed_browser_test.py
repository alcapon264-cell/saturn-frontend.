# TEST-ONLY browser test of the Discover token feed (r688). Drives the real page in Chrome; every market-data call is answered by
# local fixtures (fake test tokens, never shipped). Run from a scratch folder:
#   sed "s/APP_ID:'cmv1ke5s6006p0fjruyd2obw5'/APP_ID:''/" index.html > /tmp/ft/index.html  (and patch onbEvaluate as in make_test_html)
#   cd /tmp/ft && python3 feed_browser_test.py sol|all [withnew]
# TEST-ONLY: drives the real page in Chrome with every external market-data call answered by local fixtures (fake test tokens, never shipped).
import json, re, sys, threading, http.server, functools, time, random
from playwright.sync_api import sync_playwright
B58='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
def mint(i,p='T'):
    r=random.Random(i*7919+ord(p)); return (p+''.join(r.choice(B58) for _ in range(43)))[:44]
NOW=int(time.time()*1000)
TOK={}
def pair(m,i):
    return {"chainId":"solana","dexId":"raydium","pairAddress":mint(i,'P'),"baseToken":{"address":m,"name":"Test %d"%i,"symbol":"T%d"%i},
            "priceUsd":str(0.001*(i+1)),"marketCap":200000+i*1000,"fdv":200000+i*1000,"priceChange":{"h24":5+i%40,"h1":1,"m5":1,"h6":2},
            "liquidity":{"usd":30000},"volume":{"h24":10000+i},"txns":{"h24":{"buys":80,"sells":40}},"pairCreatedAt":NOW-(i+2)*3600_000,"info":{}}
POOLS={'trending_pools':[mint(i) for i in range(0,400)],'new_pools':[mint(i,'N') for i in range(0,400)],'pools':[mint(i,'V') for i in range(0,400)]}
ALL={}
for k,l in POOLS.items():
    for i,m in enumerate(l): ALL[m]=i
LIVE_HOT=[mint(i,'L') for i in range(5)]
for i,m in enumerate(LIVE_HOT): ALL[m]=1000+i
REQ={'gt':[], 'dex':0}
LIVE_NEW=[mint(i,'Z') for i in range(4)]
for i,m in enumerate(LIVE_NEW): ALL[m]=2000+i
WITH_NEW=len(sys.argv)>2
def handle(route):
    u=route.request.url
    if u.startswith('http://127.0.0.1'): return route.continue_()
    m=re.search(r'/networks/solana/(trending_pools|new_pools|pools)\?page=(\d+)',u) or re.search(r'p=%2Fnetworks%2Fsolana%2F(trending_pools|new_pools|pools)%3Fpage%3D(\d+)',u)
    if m:
        src,pg=m.group(1),int(m.group(2)); REQ['gt'].append((src,pg))
        ids=POOLS[src][(pg-1)*20:pg*20]
        return route.fulfill(status=200,content_type='application/json',body=json.dumps({"data":[{"id":"solana_"+x,"relationships":{"base_token":{"data":{"id":"solana_"+x}}}} for x in ids]}))
    m=re.search(r'dexscreener\.com/tokens/v1/solana/([^?]+)',u)
    if m:
        REQ['dex']+=1; ids=m.group(1).split(',')
        return route.fulfill(status=200,content_type='application/json',body=json.dumps([pair(x,ALL.get(x,7)) for x in ids if x in ALL]))
    if 'dexscreener.com/token-boosts' in u or 'dexscreener.com/token-profiles' in u:
        return route.fulfill(status=200,content_type='application/json',body=json.dumps([{"chainId":"solana","tokenAddress":x} for x in POOLS['trending_pools'][:30]]))
    m=re.search(r'/v1/tok/feed\?kind=(hot|new)',u)
    if m:
        k=m.group(1); L=LIVE_HOT if k=='hot' else (LIVE_NEW if WITH_NEW else [])
        return route.fulfill(status=200,content_type='application/json',body=json.dumps({"ok":True,"kind":k,"recording":True,"tokens":[{"mint":x,"name":"Live %d"%i,"symbol":"L%d"%i,"mcUsd":300000,"priceUsd":0.0003,"born":(int(time.time()*1000)-30000-i*1000),"buys":30,"sells":5,"traders":20,"chg":12,"buySol":5,"sellSol":1,"solUsd":200} for i,x in enumerate(L)]}))
    return route.fulfill(status=404,content_type='application/json',body='{}')
H=functools.partial(http.server.SimpleHTTPRequestHandler,directory='.')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8765),functools.partial(Q,directory='.'));threading.Thread(target=srv.serve_forever,daemon=True).start()
def ids(page):
    return page.eval_on_selector_all('#grid [data-go]','els=>els.map(e=>e.dataset.go)')
res={}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.route('**/*',handle)
    page=ctx.new_page(); errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    net=sys.argv[1] if len(sys.argv)>1 else 'sol'
    page.add_init_script("window.__TEST_NO_ONB=1;try{sessionStorage.setItem('sat-net','%s');localStorage.setItem('sat-onb-done','1')}catch(e){}"%net)
    page.goto('http://127.0.0.1:8765/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate();location.hash='#/x';setTimeout(()=>location.hash='#/',50)}catch(e){}"); page.wait_for_timeout(6000)
    page.screenshot(path='s_%s_0.png'%net)
    for tab in ['hot','new','gainers','followed']:
        try: page.click('#tabs [data-v="%s"]'%tab,timeout=3000)
        except Exception as e: res[tab]='no tab: '+str(e)[:80]; continue
        page.wait_for_timeout(2500); first=ids(page)
        for i in range(int(__import__('os').environ.get('N','12'))):
            page.mouse.wheel(0,4000); page.wait_for_timeout(700)
        page.wait_for_timeout(1500); after=ids(page)
        st=page.evaluate("JSON.stringify(window.INF&&INF.state&&INF.state())")
        res[tab+'_state']=st[:400] if st else None
        res[tab+'_top']=[x[:3] for x in after[:8]]
        res[tab]={'first':len(first),'afterScroll':len(after),'unique':len(set(after)),'liveOnTop':after[:5]==LIVE_HOT if tab=='hot' else None,
                  'newLiveOnTop':(after[:4]==LIVE_NEW) if tab=='new' and WITH_NEW else None}
        page.evaluate('window.scrollTo(0,0)')
    page.click('#tabs [data-v="hot"]'); page.wait_for_timeout(2000); back=ids(page)
    res['backToHot']={'n':len(back),'liveOnTop':back[:5]==LIVE_HOT,'dups':len(back)-len(set(back))}
    page.screenshot(path='s_%s_1.png'%net)
    res['gtCalls']=len(REQ['gt']); res['gtDistinct']=len(set(REQ['gt'])); res['errors']=errs[:5]
    print(json.dumps(res,indent=1))
    b.close()
srv.shutdown()
