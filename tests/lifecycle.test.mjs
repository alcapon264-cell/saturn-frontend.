// Regression tests for the profile position lifecycles (agg in index.html). Mocked trades, not real transactions.
// Run: node tests/lifecycle.test.mjs
import fs from 'fs';import assert from 'assert';
const src=fs.readFileSync(new URL('../index.html',import.meta.url),'utf8');
const a=src.indexOf('function agg(trades){'),b=src.indexOf('const SHUT=new Set();');
const agg=new Function(src.slice(a,b)+';return agg')();
const B=(t,tok,sol,m='M')=>({mint:m,side:'buy',tokenAmt:tok,solAmt:sol,time:t}),S=(t,tok,sol,m='M')=>({mint:m,side:'sell',tokenAmt:tok,solAmt:sol,time:t});
let r=agg([B(1,100,1),B(2,50,1),S(3,40,1)]);assert.equal(r.length,1);assert.equal(r[0].fin,false);                       // buy, buy more, partial sell: one open lifecycle
r=agg([B(1,100,1),S(2,100,3)]);assert.equal(r[0].fin,true);assert.equal(r[0].sS-r[0].eS,2);                              // full sell closes, realized 2
r=agg([B(1,100,1),S(2,100,3),B(3,10,5)]);assert.equal(r.length,2);assert.equal(r[0].sS,3);assert.equal(r[1].cy,2);       // new buy = new lifecycle, old unchanged
r=agg([B(1,100,1),S(2,100,3),B(3,10,5),S(4,10,1)]);assert.equal(r[0].eT,100);assert.equal(r[0].sT,100);                  // later trades never touch a closed lifecycle
assert.equal(agg([S(1,50,2)]).length,0);                                                                                  // sell without a recorded buy is ignored
assert.equal(agg([B(1,100,1),S(2,99,2)])[0].fin,true);                                                                    // dust closes
assert.equal(agg([B(1,100,1),S(2,90,2)])[0].fin,false);                                                                   // real leftover stays open
r=agg([B(1,10,1,'A'),B(2,10,1,'B'),S(3,10,2,'A')]);assert.equal(r.length,2);                                              // tokens never mix
assert.equal(agg([S(2,100,3),B(1,100,1)])[0].fin,true);                                                                   // out-of-order input is sorted by time
const dup=agg([B(1,100,1),S(2,100,3),S(2,100,3)]);assert.equal(dup.length,1);assert.equal(dup[0].sT,100);                  // an extra sell after close has no lifecycle to hit
console.log('lifecycle tests ok');
