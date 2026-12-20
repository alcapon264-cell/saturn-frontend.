import json,sys,time
import sys; sys.argv=[sys.argv[0],"stored"]
exec(open('athspeed.py').read().split("def measure")[0])
MODE='stored'
JS="""async()=>{const t=S.cur;t.mcSupply=1e9;t.mcSrc='Pump.fun graduated token: live pool price x on-chain mint supply';
 const st=SatATH.state(t);st.p=Math.max(st.p,0.02);
 const q=()=>{const g=s=>{const e=document.querySelector(s);return e?e.textContent.trim():null};return {hp:g('#r83-price .p'),mc:g('#r83-stats .s b'),ath:g('#ath .ath-v'),chart:(()=>{try{const P=SChart.pts||[];return P.length?Math.round(P[P.length-1].v):null}catch(e){return null}})(),mcRaw:Math.round(S.cur.mc)}};
 const wait=async(f,ms=3000)=>{const t0=performance.now();while(performance.now()-t0<ms){if(f())return Math.round(performance.now()-t0);await new Promise(r=>requestAnimationFrame(r))}return null};
 const out=[];const steps=[['A up',0.0150],['B down',0.0140],['C new high',0.0215],['C2 higher',0.0230],['D drop after ATH',0.0190]];
 await new Promise(r=>setTimeout(r,1500));
 for(const [name,price] of steps){const b=q();const t0=performance.now();applyMarket({price},'PumpAPI stream');
  const hpMs=await wait(()=>q().hp!==b.hp,2000),mcMs=await wait(()=>q().mc!==b.mc,2000),athMs=await wait(()=>q().ath!==b.ath,2500);
  await new Promise(r=>setTimeout(r,1200));const a=q();const chMs=await wait(()=>q().chart===Math.round(S.cur.mc),2000);out.push({name,price,hpMs,chMs,ath:a.ath,mc:a.mc,mcRaw:a.mcRaw,chart:a.chart,athLabel:(document.querySelector('#ath .ath-l')||{}).textContent})}
 return out}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True); ctx.route('**/*',handle3)
    page=ctx.new_page(); page.add_init_script("window.__TEST_NO_ONB=1;try{sessionStorage.setItem('sat-net','sol')}catch(e){}")
    page.goto('http://127.0.0.1:8765/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate();location.hash='#/x';setTimeout(()=>location.hash='#/',50)}catch(e){}"); page.wait_for_timeout(3000)
    page.evaluate("location.hash='#/token/%s'"%TOKN); page.wait_for_timeout(6000)
    for r in page.evaluate(JS): print(json.dumps(r))
    b.close()
srv.shutdown()
