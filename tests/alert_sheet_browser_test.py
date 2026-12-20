# TEST-ONLY: drives the r695 price-alert sheet on a token page (set, quick set, pill, edit, remove, price alert, hit). Needs realmock fixtures.
import json,sys,time
exec(open('realmock.py').read().split("SHEET=")[0])
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True); ctx.route('**/*',h4)
    page=ctx.new_page(); errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    page.add_init_script("window.__TEST_NO_ONB=1;try{sessionStorage.setItem('sat-net','sol')}catch(e){}")
    page.goto('http://127.0.0.1:8765/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate();location.hash='#/x';setTimeout(()=>location.hash='#/',50)}catch(e){}"); page.wait_for_timeout(2500)
    page.evaluate("location.hash='#/token/%s'"%MINT); page.wait_for_timeout(8000)
    # real path: chart settings -> Set alert
    page.click('#r83-set'); page.wait_for_timeout(700); page.click('#sc-sheet [data-v2="alert"]'); page.wait_for_timeout(700)
    r={'sheetOpen':page.evaluate("!!document.querySelector('#pa2-sh.on')"),'oldBoxVisible':page.evaluate("(()=>{const a=document.getElementById('sc-alert');return !!(a&&a.offsetHeight)})()")}
    page.screenshot(path='impl_1_empty.png')
    page.click('#pa2-sh [data-pa2="q"][data-f="1.25"]'); page.wait_for_timeout(300)
    r['afterQuick']=page.evaluate("({v:document.querySelector('.pa2-in').value,dir:document.querySelector('.pa2-dir').textContent,go:document.querySelector('.pa2-go').textContent})")
    page.fill('#pa2-sh .pa2-in','22k'); page.wait_for_timeout(200)
    r['typed']=page.evaluate("({dir:document.querySelector('.pa2-dir').textContent,go:document.querySelector('.pa2-go').textContent})")
    page.screenshot(path='impl_2_typed.png')
    page.click('#pa2-sh .pa2-go'); page.wait_for_timeout(1500)
    r['stored']=page.evaluate("SAlert.get()"); r['pill']=page.evaluate("(document.getElementById('pa2-pill')||{}).textContent||null")
    page.screenshot(path='impl_3_armed.png')
    page.click('#pa2-pill'); page.wait_for_timeout(600); r['reopenValue']=page.evaluate("document.querySelector('.pa2-in').value"); page.screenshot(path='impl_4_edit.png')
    page.click('#pa2-sh [data-pa2="rm"]'); page.wait_for_timeout(300); page.click('#pa2-sh [data-pa2="x"]'); page.wait_for_timeout(800)
    r['afterRemove']={'stored':page.evaluate("SAlert.get()"),'pill':page.evaluate("!!document.getElementById('pa2-pill')")}
    page.click('#r83-set'); page.wait_for_timeout(600); page.click('#sc-sheet [data-v2="alert"]'); page.wait_for_timeout(500)
    page.click('#pa2-sh [data-pa2="m"][data-v="price"]'); page.wait_for_timeout(200); page.fill('#pa2-sh .pa2-in','0.000018'); page.wait_for_timeout(200)
    r['priceDown']=page.evaluate("document.querySelector('.pa2-dir').textContent"); page.keyboard.press('Enter'); page.wait_for_timeout(800)
    r['priceStored']=page.evaluate("SAlert.get()"); r['pill2']=page.evaluate("(document.getElementById('pa2-pill')||{}).textContent||null")
    # fire: price drops below
    page.evaluate("()=>{applyMarket({price:0.0000175},'PumpAPI stream');try{SAlert.check(S.cur)}catch(e){}}"); page.wait_for_timeout(1200)
    r['afterHit']={'stored':page.evaluate("SAlert.get()"),'pill':page.evaluate("!!document.getElementById('pa2-pill')"),'banner':page.evaluate("document.body.innerText.includes('hit your alert')")}
    page.screenshot(path='impl_5_hit.png'); r['errors']=errs[:5]
    print(json.dumps(r,indent=1)); b.close()
srv.shutdown()
