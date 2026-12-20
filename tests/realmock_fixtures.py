# Mock screens drawn on the REAL Saturn page (real CSS, real sheet, real chart, real alert line, real notify banner); only the market data is a local stand-in.
import json,re,time,math,urllib.parse,sys
sys.argv=[sys.argv[0],'sol']
exec(open('run.py').read().split("res={}")[0])
MINT='MuskRat'+'1'*33+'pump'; MINT=MINT[:44]
PRICE=0.00001969
def pairJ():
    return [{"chainId":"solana","dexId":"pumpswap","pairAddress":"MRpoo1"+"2"*38,"baseToken":{"address":MINT,"name":"The Musk-rat","symbol":"Musk-rat"},
      "priceUsd":str(PRICE),"marketCap":19690,"fdv":19690,"priceChange":{"h24":1014,"h1":12,"m5":3,"h6":40},"liquidity":{"usd":0},"volume":{"h24":55800},
      "txns":{"h24":{"buys":420,"sells":310}},"pairCreatedAt":int(time.time()*1000)-5*60000,"info":{}}]
def h4(route):
    u=route.request.url
    if 'dexscreener.com/tokens/v1/solana/' in u and MINT in u:
        return route.fulfill(status=200,content_type='application/json',body=json.dumps(pairJ()))
    if '/api/ath' in u: return route.fulfill(status=200,content_type='application/json',body=json.dumps({"ok":True,"athUsd":0.0000229,"full":True}))
    m=re.search(r'/ohlcv/(minute|hour|day)',u) or re.search(r'%2Fohlcv%2F(minute|hour|day)',u)
    if m:
        now=int(time.time()); L=[]
        for i in range(60):
            v=0.0000195+0.0000022*math.sin(i/4.0)+0.0000011*math.sin(i/1.7)
            L.append([now-(60-i)*60,v,v*1.02,v*0.98,v,100])
        L[-1][4]=PRICE
        return route.fulfill(status=200,content_type='application/json',body=json.dumps({"data":{"attributes":{"ohlcv_list":L[::-1]}}}))
    return handle(route)
SHEET="""()=>{const sh=document.getElementById('sc-sheet');const body=sh.querySelector('.sv2-body');
 sh.querySelector('.sv2-hd h3').textContent='Price alert';
 const seg=body.querySelector('.sv2-seg').cloneNode(true),tfs=body.querySelector('.sv2-tfs').cloneNode(true);
 body.innerHTML='';const L=t=>{const d=document.createElement('div');d.className='sv2-l';d.textContent=t;body.appendChild(d)};
 L('Alert on');body.appendChild(seg);
 const amt=document.createElement('div');amt.style.cssText='display:flex;flex-direction:column;align-items:center;gap:10px;padding:20px 0 8px';
 amt.innerHTML='<div class="sv2-now" style="margin:0">Now: MC $19.7K</div><div style="font-weight:800;font-size:48px;letter-spacing:-.03em;color:#f2f2f2;line-height:1">$22K<span style="display:inline-block;width:2px;height:40px;background:#e8b84f;margin-left:5px;vertical-align:-3px"></span></div><div style="display:flex;align-items:center;gap:6px;padding:6px 12px;border-radius:99px;background:rgba(99,247,174,.12);color:#63f7ae;font-size:13px;font-weight:600">▲ Rises above · +11.7% from now</div>';
 body.appendChild(amt);
 L('Quick set');const vals=['−25%','−10%','+10%','+25%','2×'];[...tfs.children].forEach((b,i)=>{if(i>=vals.length){b.remove();return}b.textContent=vals[i];b.classList.toggle('on',false);b.removeAttribute('data-v2')});tfs.style.cssText='display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px';body.appendChild(tfs);
 const go=document.createElement('button');go.type='button';go.textContent='Create alert at $22K';go.style.cssText='margin:22px 0 8px;width:100%;height:54px;border:0;border-radius:16px;background:#e8b84f;color:#111;font-weight:700;font-size:17px;font-family:inherit';body.appendChild(go);
 const n=document.createElement('div');n.className='sv2-now';n.textContent='Notifies while Saturn is open on this device';n.style.cssText='text-align:center;padding-bottom:10px';body.appendChild(n);return true}"""
ARMED="""()=>{SAlert.put({metric:'mc',dir:'up',target:22000,at:Date.now()});try{SAlert.mark()}catch(e){};try{SChart.sched&&SChart.sched()}catch(e){};try{SChart.draw&&SChart.draw()}catch(e){}
 const p=document.getElementById('r83-price');const pill=document.createElement('div');pill.style.cssText='display:inline-flex;align-items:center;gap:8px;height:34px;margin:10px 0 0;padding:0 14px 0 10px;border-radius:99px;background:rgba(232,184,79,.12);border:1px solid rgba(232,184,79,.45);color:#e8b84f;font-size:13px;font-weight:600';
 pill.innerHTML='<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg>Alert at $22K MC · +11.7% to go ›';
 p.insertAdjacentElement('afterend',pill);return true}"""
HIT="""()=>{const t=S.cur;SAlert.put(null);try{SChart.sched&&SChart.sched()}catch(e){};const pl=[...document.querySelectorAll('div')].find(d=>/^Alert at \$22K/.test(d.textContent||'')&&d.children.length===1);if(pl)pl.remove();notify({kind:'watch',title:(t.tick||t.name)+' hit your alert',sub:'Reached $22K market cap',btn:'View',ms:60000,go:()=>{}});return true}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=3,is_mobile=True,has_touch=True); ctx.route('**/*',h4)
    page=ctx.new_page(); page.add_init_script("window.__TEST_NO_ONB=1;try{sessionStorage.setItem('sat-net','sol')}catch(e){}")
    page.goto('http://127.0.0.1:8765/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate();location.hash='#/x';setTimeout(()=>location.hash='#/',50)}catch(e){}"); page.wait_for_timeout(2500)
    page.evaluate("location.hash='#/token/%s'"%MINT); page.wait_for_timeout(9000)
    page.screenshot(path='real_0_today.png')
    page.click('#r83-set'); page.wait_for_timeout(900); page.evaluate(SHEET); page.wait_for_timeout(500); page.screenshot(path='real_1_sheet.png')
    page.click('#sc-sheet .sv2-dn'); page.wait_for_timeout(700)
    page.evaluate(ARMED); page.wait_for_timeout(1500); print(page.evaluate("()=>JSON.stringify({a:SAlert.get(),mode:SChart.mode,sf:SChart.sf&&SChart.sf()})")); page.wait_for_timeout(1500); page.screenshot(path='real_2_armed.png')
    page.evaluate(HIT); page.wait_for_timeout(1200); page.screenshot(path='real_3_hit.png')
    b.close()
srv.shutdown()
