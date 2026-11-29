// r222 Pulse feed tests. Runs the exact r222 block sliced out of pulse160.js with stubbed browser globals. All trade data is synthetic test data.
import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
const pick=(...c)=>c.find(u=>{try{return fs.existsSync(u)}catch(e){return false}});
const SRC_URL=process.env.SAT_SRC||pick(new URL('../index143.html',import.meta.url),new URL('../index.html',import.meta.url));
const SRC=fs.readFileSync(SRC_URL,'utf8');
const i=SRC.indexOf('/* ===== Saturn r222');assert.ok(i>0,'r222 block present');const BLOCK=SRC.slice(i,SRC.indexOf('})();',SRC.indexOf('window.__satQ2',i))+5);
function boot(store={}){const LP=new Map(),LPT=new Map(),BUY=new Map(),NM=new Map(),TR=new Map();
 const win={__p2T:{LP,LPT,BUY,NM,MCU:new Map(),SOLD:new Set(),entryOf:x=>x.pE>0?x.pE:(x.solAmt>0&&x.tokenAmt>0?x.solAmt/x.tokenAmt:null),tokOf:()=>null},__p2TR:TR,socItem(){},SocialPage(){return''},socPaintFeed(){}};
 const ls={getItem:k=>k in store?store[k]:null,setItem:(k,v)=>{store[k]=String(v)}};
 const doc={addEventListener(){},querySelectorAll:()=>[],getElementById:()=>null,documentElement:{classList:{toggle(){},add(){},remove(){}}}};
 new Function('window','document','localStorage','setInterval','addEventListener','SOLUSD','S','SOC','WP','short','socSol','agoSec','R18','socAv','prAv','Empty','toast',BLOCK)
  (win,doc,ls,()=>0,()=>0,100,{view:'social'},{tab:'global',fw:[]},{name:w=>'Name '+String(w).slice(0,3)},m=>m.slice(0,4),s=>s+' SOL',()=>'1m',{n:()=>0},()=>'',()=>'',()=>'',()=>{});
 return{Q:win.__satQ2,LP,LPT,BUY,TR,win,store}}
const buy=(o={})=>({signature:'sigB',mint:'MINT',wallet:'W1',side:'buy',solAmt:2,tokenAmt:2000,pE:0.001,usdAmt:200,time:1000,...o});
test('unrealized P&L uses the live price: 2 SOL buy at 0.001, live 0.0015 -> +$100 / +50%',()=>{const{Q,LP,LPT}=boot();LP.set('MINT',0.0015);LPT.set('MINT',Date.now());const P=Q.pl(buy());assert.equal(P.kind,'unrealized');assert.ok(Math.abs(P.usd-100)<1e-9);assert.ok(Math.abs(P.pct-50)<1e-9)});
test('no live price -> no P&L (nothing invented)',()=>{const{Q}=boot();assert.equal(Q.pl(buy()),null)});
test('live price older than 5 minutes is flagged stale',()=>{const{Q,LP,LPT}=boot();LP.set('MINT',0.002);LPT.set('MINT',Date.now()-301000);assert.equal(Q.pl(buy()).stale,true)});
test('realized P&L of a sell vs the same wallet\'s buy, capped at the bought amount',()=>{const{Q,BUY}=boot();BUY.set('W1|MINT',buy());
 const P=Q.pl({signature:'sigS',mint:'MINT',wallet:'W1',side:'sell',solAmt:6,tokenAmt:3000,pE:0.002,time:2000});
 assert.equal(P.kind,'realized');assert.ok(Math.abs(P.usd-2000*0.001*100)<1e-9,'only 2000 of the 3000 sold tokens came from this buy');assert.ok(Math.abs(P.pct-100)<1e-9)});
test('sell without a known buy, or a buy from another wallet -> no P&L',()=>{const{Q,BUY}=boot();const s={mint:'MINT',wallet:'W1',side:'sell',solAmt:1,tokenAmt:1000,pE:0.001,time:2000};
 assert.equal(Q.pl(s),null);BUY.set('W2|MINT',buy({wallet:'W2'}));assert.equal(Q.pl(s),null)});
test('a buy that happened after the sell is not used',()=>{const{Q,BUY}=boot();BUY.set('W1|MINT',buy({time:3000}));assert.equal(Q.pl({mint:'MINT',wallet:'W1',side:'sell',solAmt:1,tokenAmt:1000,pE:0.002,time:2000}),null)});
test('filters: closed positions off hides sells; trades off keeps only 2x+ buys; perps shows nothing',()=>{
 const{Q,LP,LPT,store}=boot({'sat-pulse-f222':JSON.stringify({a:'all',tr:false,cl:false,ms:true})});LPT.set('MINT',Date.now());
 LP.set('MINT',0.0015);assert.equal(Q.pass(buy()),false);LP.set('MINT',0.0025);assert.equal(Q.pass(buy()),true);assert.equal(Q.pass({...buy(),side:'sell'}),false);
 const b=boot({'sat-pulse-f222':JSON.stringify({a:'perps',tr:true,cl:true,ms:true})});assert.equal(b.Q.pass(buy()),false)});
test('saved filters are read back; junk asset values fall back to All',()=>{assert.equal(boot({'sat-pulse-f222':JSON.stringify({a:'token',cl:false})}).Q.FL.cl,false);assert.equal(boot({'sat-pulse-f222':JSON.stringify({a:'<x>'})}).Q.FL.a,'all')});
test('the live socket URL constant is untouched by the build',()=>{const h=SRC;assert.equal((h.match(/const SATURN_LIVE_WS_URL=/g)||[]).length,1)});
test('r224 perps/stocks/prediction rows: asset chips pick their kind; closes follow "Closed positions"; server P&L kept as-is',()=>{
 const a={kind:'perp',dir:'Open Long',usd:42000,pnl:{kind:'unrealized',usd:1200,pct:2.8},got:Date.now()},c={kind:'stock',dir:'Close Long',usd:5200,pnl:{kind:'realized',usd:212},got:Date.now()},p={kind:'predict',side:'buy',usd:2100,pnl:null,got:Date.now()};
 let b=boot({'sat-pulse-f222':JSON.stringify({a:'perps'})});assert.equal(b.Q.pass(a),true);assert.equal(b.Q.pass(c),false);assert.equal(b.Q.pass(p),false);
 b=boot({'sat-pulse-f222':JSON.stringify({a:'all',cl:false})});assert.equal(b.Q.pass(c),false);assert.equal(b.Q.pass(a),true);
 assert.equal(b.Q.pl(a).usd,1200);assert.equal(b.Q.pl(c).kind,'realized');assert.equal(b.Q.pl(p),null);
 assert.equal(b.Q.pl({...a,got:Date.now()-301000}).stale,true)});
