// r220 wallet-data regression tests. Deterministic: every chain/RPC response here is MOCKED.
// They exercise the exact code shipped in trader159.js (sliced out of the file), not a copy.
import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
const SRC=fs.readFileSync(process.env.SAT_SRC||new URL('../index.html',import.meta.url),'utf8');
const slice=(a,b)=>{const i=SRC.indexOf(a);assert.ok(i>=0,'marker '+a);const j=SRC.indexOf(b,i);assert.ok(j>i,'end '+b);return SRC.slice(i,j+b.length)};
const W='WaLLetAaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa1',W2='WaLLetBbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb2',SOLM='So11111111111111111111111111111111111111112',M='MintXxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx';

/* ---------- 1. transfer vs trade classification (satMove) ---------- */
// on a build without satMove (pre-r220) every parsed movement was accepted as-is: model that so the same tests show the old failures
const satMove=SRC.includes('function satMove(')?new Function(slice('function satMove(','/*SATMOVE-END*/')+';return satMove')():(t,m,w,p)=>p;
const tx=({keys,pre,post,fee=5000,tokPre=[],tokPost=[]})=>({meta:{fee,preBalances:pre,postBalances:post,preTokenBalances:tokPre,postTokenBalances:tokPost},transaction:{message:{accountKeys:keys.map(k=>({pubkey:k}))}}});
test('received tokens in someone else\'s tx are NOT a buy (old code: bought for the sender\'s fee)',()=>{
 const t=tx({keys:[W2,W],pre:[1e9,5e8],post:[1e9-5000-2039280,5e8]});const p={side:'buy',solAmt:0.000005,tokenAmt:1000};
 assert.equal(satMove(t,M,W,p,SOLM),null)});
test('sending all tokens away + closing the account is NOT a sell (old code: sold for 0.002 SOL)',()=>{
 const t=tx({keys:[W],pre:[1e9],post:[1e9-5000+2039280]});assert.equal(satMove(t,M,W,{side:'sell',solAmt:0.00204,tokenAmt:1000},SOLM),null)});
test('a real pump.fun buy (SOL straight from the wallet) is kept, fee excluded',()=>{
 const t=tx({keys:[W],pre:[2e9],post:[2e9-5000-500000000]});const r=satMove(t,M,W,{side:'buy',solAmt:0.5,tokenAmt:1e6,usdAmt:70,price:0.00007},SOLM);
 assert.ok(r);assert.equal(r.side,'buy');assert.ok(Math.abs(r.solAmt-0.5)<1e-9)});
test('a real sell is kept with the right proceeds',()=>{
 const t=tx({keys:[W],pre:[1e9],post:[1e9-5000+300000000]});const r=satMove(t,M,W,{side:'sell',solAmt:0.3,tokenAmt:1e6},SOLM);assert.ok(r);assert.ok(Math.abs(r.solAmt-0.3)<1e-9)});
test('a swap with a wrapped-SOL leg is trusted as parsed',()=>{
 const t=tx({keys:[W],pre:[1e9],post:[1e9-5000],tokPre:[{owner:W,mint:SOLM}],tokPost:[{owner:W,mint:SOLM}]});
 const p={side:'buy',solAmt:1.2,tokenAmt:5};assert.equal(satMove(t,M,W,p,SOLM),p)});
test('wallet not among the transaction keys -> not attributed',()=>{assert.equal(satMove(tx({keys:[W2],pre:[1],post:[1]}),M,W,{side:'buy',solAmt:1},SOLM),null)});

/* ---------- 2. holdings discovery (window.socHoldings) ---------- */
function holdingsFn(rpc){const win={};new Function('window','solRpc','TOKEN_PROGRAM_ID','TOKEN22_PROGRAM_ID',slice('window.socHoldings=async function(w){','({mint,amt}))};'))(win,rpc,'T1','T22');return win.socHoldings}
const acct=(mint,ui,owner=W)=>({account:{data:{parsed:{info:{mint,owner,tokenAmount:{uiAmountString:String(ui)}}}}}});
test('duplicate token accounts of one mint are summed, zero balances dropped, Token-2022 included',async()=>{
 const f=holdingsFn(async(m,[w,{programId}])=>({value:programId==='T1'?[acct(M,'1.5'),acct(M,'2.25'),acct('Zero',"0")]:[acct('T22Mint','7')]}));
 const h=await f(W);const by=Object.fromEntries(h.map(x=>[x.mint,x.amt]));assert.equal(by[M],3.75);assert.equal(by.T22Mint,7);assert.ok(!('Zero' in by))});
test('small legitimate balances and nonstandard decimals are kept exactly as the chain reports them',async()=>{
 const f=holdingsFn(async(m,[w,{programId}])=>({value:programId==='T1'?[acct('Tiny','0.000001'),acct('Dec2','12.34')]:[]}));
 const by=Object.fromEntries((await f(W)).map(x=>[x.mint,x.amt]));assert.equal(by.Tiny,0.000001);assert.equal(by.Dec2,12.34)});
test('no cap: a wallet with 500 token accounts keeps all of them',async()=>{
 const many=Array.from({length:500},(_,i)=>acct('M'+i,'1'));const f=holdingsFn(async(m,[w,{programId}])=>({value:programId==='T1'?many:[]}));assert.equal((await f(W)).length,500)});
test('an RPC failure is a failure (rejects), never an empty wallet',async()=>{
 const f=holdingsFn(async()=>{throw new Error('429')});await assert.rejects(()=>f(W))});

/* ---------- 3. open / closed positions (agg + model) ---------- */
function modelEnv(P,prices){const SOC={pf:{[W]:P}};const tokOf=m=>({id:m,tick:m,mc:1e6}),nowSol=m=>prices[m]||0,su=()=>140;
 return new Function('SOC','tokOf','nowSol','su',slice('const FROZE=new Map();','return{A,open,closed,c30,tr30,pos30,cover:now-oldest>=29*86400,oldest,unreal,known,P}}')+';return model')(SOC,tokOf,nowSol,su)}
const T0=Math.floor(Date.now()/1000)-3600,buy=(mint,tok,sol,dt=0)=>({side:'buy',mint,tokenAmt:tok,solAmt:sol,time:T0+dt}),sell=(mint,tok,sol,dt=10)=>({side:'sell',mint,tokenAmt:tok,solAmt:sol,time:T0+dt});
test('completely sold -> closed with realized result, not an active holding',()=>{
 const M2=modelEnv({trades:[buy('A',100,1),sell('A',100,1.5)],hold:[]},{A:0.02})(W);assert.equal(M2.open.length,0);assert.equal(M2.closed.length,1);assert.ok(Math.abs(M2.closed[0].pnl-0.5)<1e-9)});
test('partially sold -> open with the REMAINING on-chain balance',()=>{
 const M2=modelEnv({trades:[buy('A',100,1),sell('A',40,0.6)],hold:[{mint:'A',amt:60}]},{A:0.012})(W);assert.equal(M2.open.length,1);assert.equal(M2.open[0].q,60)});
test('transferred away (balance 0, no sell) -> neither open nor a realized sale',()=>{
 const M2=modelEnv({trades:[buy('A',100,1)],hold:[]},{A:0.01})(W);assert.equal(M2.open.length,0);assert.equal(M2.closed.length,0)});
test('held but bought before the loaded history -> open "holding" row with live value and NO invented profit',()=>{
 const M2=modelEnv({trades:[],hold:[{mint:'H',amt:1000}]},{H:0.001})(W);assert.equal(M2.open.length,1);assert.equal(M2.open[0].pnl,null);assert.ok(Math.abs(M2.open[0].hv-1)<1e-9)});
test('dust holdings under $1 are not listed as positions',()=>{assert.equal(modelEnv({trades:[],hold:[{mint:'D',amt:1}]},{D:0.000001})(W).open.length,0)});
test('holdings not yet read -> open rows are flagged as unverified',()=>{
 const M2=modelEnv({trades:[buy('A',100,1)],hold:null},{A:0.01})(W);assert.equal(M2.open.length,1);assert.equal(M2.open[0].unv,true)});
test('a "trade" counts positions, not transactions',()=>{
 const tr=[];for(let i=0;i<30;i++)tr.push(buy('A',1,0.01,i));tr.push(sell('A',30,0.5,40));const M2=modelEnv({trades:tr,hold:[]},{A:0.02})(W);assert.equal(M2.pos30,1)});

/* ---------- 4. balance headline (balHtml) ---------- */
function balEnv(P,prices,u=140){const SOC={pf:{[W]:P}};return new Function('SOC','prHide','su','nowSol','usd','e','money',slice('function balHtml(w,M){','</div>`}</div>`}')+';return balHtml')(SOC,()=>false,()=>u,m=>prices[m]||0,v=>'$'+v.toFixed(2),x=>String(x),v=>String(v))}
test('a failed SOL read shows "Unavailable", never $0',()=>{const h=balEnv({sol:null,se:true,hold:[],he:false},{})(W,null);assert.match(h,/Unavailable/);assert.doesNotMatch(h,/\$0/)});
test('tokens still loading are said so and not silently counted as zero',()=>{const h=balEnv({sol:1,hold:null,he:false},{})(W,null);assert.match(h,/tokens loading/)});
test('token balances that failed to load are flagged',()=>{const h=balEnv({sol:1,hold:null,he:true},{})(W,null);assert.match(h,/token balances unavailable/)});
test('held tokens without a price are counted, not hidden',()=>{const h=balEnv({sol:1,hold:[{mint:'A',amt:5},{mint:'B',amt:5}],he:false},{A:0.1})(W,null);assert.match(h,/1 token without a price/)});
test('total = SOL + priced tokens',()=>{const h=balEnv({sol:1,hold:[{mint:'A',amt:10}],he:false},{A:0.1})(W,null);assert.match(h,/\$280<em>\.00<\/em>/)});

/* ---------- 5. wallet isolation of locally stored profile data ---------- */
test('the profile cover is stored per wallet (switching wallets cannot show the previous wallet\'s cover)',()=>{
 assert.ok(SRC.includes("const KEY0='sat-cover-v1'"),'cover key is one per device (not per wallet)');const line=slice("const KEY0='sat-cover-v1'",'let KEY=\'\';');let me=W;const KEYW=new Function('socMe',line+';return KEYW')(()=>me);
 const a=KEYW();me=W2;const b=KEYW();me='';const c=KEYW();assert.notEqual(a,b);assert.ok(a.endsWith(W));assert.equal(c,'')});

/* ---------- 6. sends / receives for the Transactions page (satXfer) ---------- */
function xferEnv(){const win={};const f=new Function('window','SOLM',slice('const XF=new Map();','signature:sig})}catch(e){}}')+';return satXfer')(win,SOLM);return{f,list:w=>win.__satXfers(w)}}
const tb=(owner,mint,amount,dec=6)=>({owner,mint,uiTokenAmount:{amount:String(amount),decimals:dec}});
test('a token sent to another wallet is recorded as "send" with the receiver, never as a sale',()=>{const X=xferEnv();
 X.f(W,'sig1',{blockTime:1,meta:{fee:5000,preBalances:[1e9],postBalances:[1e9-5000],preTokenBalances:[tb(W,M,5000000),tb(W2,M,0)],postTokenBalances:[tb(W,M,2000000),tb(W2,M,3000000)]},transaction:{message:{accountKeys:[{pubkey:W}]}}},M);
 const r=X.list(W)[0];assert.equal(r.side,'send');assert.equal(r.tokenAmt,3);assert.equal(r.cp,W2)});
test('a token received is recorded as "receive" from the sender',()=>{const X=xferEnv();
 X.f(W,'sig2',{blockTime:1,meta:{fee:5000,preBalances:[1e9,1e9],postBalances:[1e9-5000,1e9],preTokenBalances:[tb(W2,M,9e6)],postTokenBalances:[tb(W2,M,4e6),tb(W,M,5e6)]},transaction:{message:{accountKeys:[{pubkey:W2},{pubkey:W}]}}},M);
 const r=X.list(W)[0];assert.equal(r.side,'receive');assert.equal(r.tokenAmt,5);assert.equal(r.cp,W2)});
test('plain SOL transfers are recorded, the fee alone is not',()=>{const X=xferEnv();
 X.f(W,'s3',{blockTime:1,meta:{fee:5000,preBalances:[2e9,0],postBalances:[2e9-5000-5e8,5e8],preTokenBalances:[],postTokenBalances:[]},transaction:{message:{accountKeys:[{pubkey:W},{pubkey:W2}]}}},SOLM);
 X.f(W,'s4',{blockTime:1,meta:{fee:5000,preBalances:[2e9],postBalances:[2e9-5000],preTokenBalances:[],postTokenBalances:[]},transaction:{message:{accountKeys:[{pubkey:W}]}}},SOLM);
 const L=X.list(W);assert.equal(L.length,1);assert.equal(L[0].side,'send');assert.equal(L[0].tokenAmt,0.5);assert.equal(L[0].cp,W2)});
