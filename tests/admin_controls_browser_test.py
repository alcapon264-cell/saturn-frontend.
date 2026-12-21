import json, threading, http.server, functools
exec(open('fx.py').read())
MINT_H=None
CFG={"ok":True,"features":{"perps":False,"stocks":True,"prediction":False,"launches":False,"solanaSwaps":False},"hiddenTokens":[],"pushKey":None}
posted=[]
def h2(route):
    u=route.request.url
    if '/api/app-config' in u: return route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps(CFG))
    if u.endswith('/v1/perps/hl/exchange'):
        return route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"ok":True,"exchange":{"status":"ok","response":{"type":"order","data":{"statuses":[{"filled":{"totalSz":"2","avgPx":"30","oid":777}}]}}}}))
    if '/v1/perps/hl/markets' in u: return route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"ok":True,"markets":[{"market":"HYPE","asset":159},{"market":"TSLA","asset":110001}]}))
    if 'clob.polymarket.com/order' in u: return route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"success":True,"orderID":"0xabc123"}))
    return handle(route)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8775),functools.partial(Q,directory='.'));threading.Thread(target=srv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.route('**/*',h2)
    page=ctx.new_page(); errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    page.add_init_script("window.__TEST_NO_ONB=1;try{localStorage.setItem('sat-onb-done','1')}catch(e){}")
    page.goto('http://127.0.0.1:8775/index.html#/'); page.wait_for_timeout(3000)
    page.evaluate("try{onbEvaluate()}catch(e){}"); page.wait_for_timeout(1500)
    page.evaluate("window.__rep=[];SyncService._post=function(p,b){window.__rep.push([p,b]);return Promise.resolve({ok:true})}")
    print('cfg loaded:', page.evaluate("JSON.stringify(SatCfg.get().features)"))
    print('perps tab visible:', page.evaluate("(()=>{const a=document.querySelector('.px-cat a[href=\"#/perps\"]');return a?getComputedStyle(a).display:'no tab'})()"))
    page.evaluate("location.hash='#/perps'"); page.wait_for_timeout(1500)
    print('#/perps screen:', page.evaluate("document.querySelector('#app h2')&&document.querySelector('#app h2').textContent"))
    page.screenshot(path='/home/claude/out/r713_off.png')
    page.evaluate("location.hash='#/perps/trade/TSLA-PERP'"); page.wait_for_timeout(1200)
    print('#/perps/trade/TSLA (stocks on, perps off):', page.evaluate("(document.querySelector('#app h2')||{}).textContent||'not blocked'"))
    page.evaluate("location.hash='#/create'"); page.wait_for_timeout(800)
    print('#/create:', page.evaluate("(document.querySelector('#app h2')||{}).textContent"))
    r=page.evaluate("""async()=>{const out={};const B='https://saturn-perps-staging.onrender.com/v1/perps/hl/exchange';
      const mk=(a,r)=>({method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({action:{type:'order',orders:[{a,b:true,p:'30',s:'2',r,t:{limit:{tif:'Ioc'}}}],grouping:'na'},nonce:1,user:'0x'+'11'.repeat(20)})});
      try{await fetch(B,mk(159,false));out.openCrypto='sent'}catch(e){out.openCrypto='blocked: '+e.message}
      try{await fetch(B,mk(159,true));out.closeCrypto='sent'}catch(e){out.closeCrypto='blocked'}
      try{await fetch(B,mk(110001,false));out.openStock='sent'}catch(e){out.openStock='blocked'}
      const pm=s=>({method:'POST',body:JSON.stringify({order:{side:s,makerAmount:'25000000',takerAmount:'50000000',tokenId:'123',maker:'0x'+'22'.repeat(20)}})});
      try{await fetch('https://clob.polymarket.com/order',pm('BUY'));out.pmBuy='sent'}catch(e){out.pmBuy='blocked'}
      try{await fetch('https://clob.polymarket.com/order',pm('SELL'));out.pmSell='sent'}catch(e){out.pmSell='blocked'}
      try{await fetch('https://pumpportal.fun/api/trade-local',{method:'POST',body:JSON.stringify({action:'create'})});out.launch='sent'}catch(e){out.launch='blocked'}
      try{await fetch('https://lite-api.jup.ag/swap/v1/swap',{method:'POST',body:JSON.stringify({quoteResponse:{inputMint:'So11111111111111111111111111111111111111112',outputMint:'Abc'}})});out.jupBuy='sent'}catch(e){out.jupBuy='blocked'}
      try{await fetch('https://lite-api.jup.ag/swap/v1/swap',{method:'POST',body:JSON.stringify({quoteResponse:{inputMint:'Abc',outputMint:'So11111111111111111111111111111111111111112'}})});out.jupSell='sent'}catch(e){}
      await new Promise(r=>setTimeout(r,1500));out.reports=window.__rep.map(x=>x[0]+' '+JSON.stringify(x[1]));return out}""")
    for k,v in r.items(): print(' ',k,':',v)
    # hidden token
    page.evaluate("""(()=>{const s=SatCfg.get();})()""")
    print('errors',errs[:3])
    b.close()
