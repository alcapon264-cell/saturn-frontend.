# TEST-ONLY browser test of token pictures (r692): broken original + Saturn metadata, EVM per-chain lookup, flaky gateway retry. Uses feed_browser_test.py fixtures; fake test images only.
import json,sys,re,urllib.parse
src=open('run.py').read().split("res={}")[0]
exec(src)
GOOD=open('good.png','rb').read(); EVM=open('evm.png','rb').read()
SOL_BROKEN='So1BrokenPic1111111111111111111111111111pmp'[:44]
EVM_ADDR='0x'+'ab'*20
FLAKY={'n':0}
def handle2(route):
    u=route.request.url
    if 'wsrv.nl' in u:
        q=urllib.parse.parse_qs(urllib.parse.urlparse(u).query); u=q.get('url',[''])[0]
    if u.startswith('https://img.test/'):
        name=u.split('/')[-1]
        if name=='broken.png': return route.fulfill(status=404,body='')
        if name=='flaky.png':
            FLAKY['n']+=1
            if FLAKY['n']<=2: return route.fulfill(status=503,body='')
        return route.fulfill(status=200,content_type='image/png',body=GOOD if name!='evm.png' else EVM)
    if '/v1/tok/meta' in u:
        ms=urllib.parse.parse_qs(urllib.parse.urlparse(u).query).get('m',[''])[0].split(',')
        meta={m:{'name':'Real','symbol':'REAL','image':'https://img.test/real.png'} for m in ms if m==SOL_BROKEN}
        return route.fulfill(status=200,content_type='application/json',body=json.dumps({'ok':True,'meta':meta}))
    m=re.search(r'/networks/([a-z0-9_-]+)/tokens/multi/([^?]+)',u)
    if m:
        net,ads=m.group(1),m.group(2).split(',')
        data=[{'attributes':{'address':a,'image_url':'https://img.test/evm.png' if (a==EVM_ADDR and net=='base') else 'missing.png'}} for a in ads]
        return route.fulfill(status=200,content_type='application/json',body=json.dumps({'data':data}))
    if re.search(r'dexscreener\.com/tokens/v1/solana/',u) and SOL_BROKEN in u:
        return route.fulfill(status=200,content_type='application/json',body=json.dumps([]))
    return handle(route)
JS_ADD="""()=>{S.items.push({id:'%s',ca:'%s',name:'Broken pic',tick:'BRK',img:'https://img.test/broken.png',chain:'sol',pcg:{},txns:{}});
 S.items.push({id:'%s',name:'Evm token',tick:'EVM',img:null,chain:'base',pcg:{},txns:{}});
 S.items.push({id:'%s',name:'Evm other chain',tick:'EVM',img:null,chain:'eth',pcg:{},txns:{}});
 S.items.push({id:'FLaky1111111111111111111111111111111111pmp',name:'Flaky',tick:'FLK',img:'https://img.test/flaky.png',chain:'sol',pcg:{},txns:{}});return true}"""%(SOL_BROKEN,SOL_BROKEN,EVM_ADDR,EVM_ADDR)
JS_READ="""()=>{const f=id=>S.items.find(x=>x.id===id);const g=(id,ch)=>S.items.find(x=>x.id===id&&x.chain===ch);
 return {solBroken:f('%s').img,evmBase:g('%s','base').img,evmEth:g('%s','eth').img,flaky:f('FLaky1111111111111111111111111111111111pmp').img}}"""%(SOL_BROKEN,EVM_ADDR,EVM_ADDR)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True); ctx.route('**/*',handle2)
    page=ctx.new_page(); page.add_init_script("window.__TEST_NO_ONB=1;try{sessionStorage.setItem('sat-net','sol')}catch(e){}")
    page.goto('http://127.0.0.1:8765/index.html#/'); page.wait_for_timeout(2500)
    page.evaluate("try{onbEvaluate();location.hash='#/x';setTimeout(()=>location.hash='#/',50)}catch(e){}"); page.wait_for_timeout(5000)
    page.evaluate(JS_ADD); page.wait_for_timeout(9000)
    r1=page.evaluate(JS_READ)
    # make the flaky picture's failure 'old' so the retry fires now instead of in 90 s
    page.evaluate("()=>{window.__satImg201.forEach(e=>{if(e.st==='bad')e.badAt=Date.now()-120000})}"); page.wait_for_timeout(20000)
    r2=page.evaluate(JS_READ)
    print(json.dumps({'after9s':r1,'afterRetry':r2,'flakyServed':FLAKY['n']}))
    b.close()
srv.shutdown()
