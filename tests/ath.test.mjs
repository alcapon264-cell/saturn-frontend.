// ATH engine (frontend, r686) regression tests. Runs the real <script id="saturn-r677-ath"> from index.html against stubs.
// Run: node tests/ath.test.mjs
import fs from 'fs'; import assert from 'assert'; import vm from 'vm';
const html = fs.readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const tag = '<script id="saturn-r677-ath">', a = html.indexOf(tag) + tag.length, code = html.slice(a, html.indexOf('</script>', a));

// one "browser": shared localStorage across page loads; each boot() is a fresh page load (empty memory)
function browser() {
  const store = {};
  const boot = ({ server } = {}) => {
    const ctx = { console, Date, Math, JSON, Number, String, Map, Set, Promise, isFinite, encodeURIComponent, setTimeout, clearTimeout, AbortController,
      localStorage: { getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = String(v); } },
      document: { body: {}, getElementById: () => null, querySelector: () => null },
      MutationObserver: class { observe() {} }, setInterval: () => 0, requestAnimationFrame: () => 0,
      chFmtM: v => (v / 1e3).toFixed(1) + 'K', chFmtP: v => String(v), BACKEND_URL: 'https://backend.test',
      chNet: t => (t.chain && t.chain !== 'sol' ? t.chain : 'solana'),
      fetch: async () => server ? { ok: true, status: 200, json: async () => server } : { ok: false, status: 503 },
      MCH: { gtGet: async () => { throw new Error('offline'); } }, S: { cur: null } };
    ctx.window = ctx; vm.createContext(ctx); vm.runInContext(code, ctx); return ctx.SatATH;
  };
  return { boot, store };
}
const tick = async () => { for (let i = 0; i < 5; i++) await new Promise(r => setTimeout(r, 0)); };
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };

// --- the required scenario, driven by LIVE verified prices (two readings >= 1 s apart) ---
{
  const B = browser(); let A = B.boot();
  const tok = { id: 'MintAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAApump', price: 100, mc: 100e9, mcSupply: 1e9 };
  const s = A.state(tok); s.p = 100; // first verified price $100 (as the server would return)
  let T = 1_000_000; const feed = p => { A._live(s, p, T); T += 1200; A._live(s, p, T); T += 1200; };
  const seen = [];
  for (const p of [100, 80, 40, 95, 105, 90]) { feed(p); seen.push(s.p); }
  assert.deepStrictEqual(seen, [100, 100, 100, 100, 105, 105]); n++;
  // r694: a new high within 3x counts on the FIRST reading (real trade price), no 1 s wait
  { const s9 = { p: 100 }; ok(A._live(s9, 110, 5) === true && s9.p === 110, 'new high within 3x is immediate'); }
  // a display never shows an unrecorded price as the ATH
  { const s8 = { p: 100, k: 'x' }; const c8 = A._calc({ id: 'x', price: 250, mc: 250e9, mcSupply: 1e9 }, s8); ok(Math.round(c8.ath) === 100e9 && c8.pct === 0, 'display = recorded ATH only'); }
  // a single huge spike reading (> 3x, not confirmed 1 s later) never becomes the ATH
  A._live(s, 999, T); A._live(s, 90, T + 1500); ok(s.p === 105, 'unconfirmed spike ignored');
  // persist, then "refresh the page": new page load, same device storage
  B.store['sat-ath2'] = JSON.stringify({ [s.k]: { p: s.p, full: true, at: Date.now() } });
  A = B.boot(); ok(A.state(tok).p === 105, 'refresh -> $105 straight from device storage, before any network');
  // a server answer that is LOWER (incomplete history, websocket reconnect, network blip) never lowers it
  A = B.boot({ server: { ok: true, athUsd: 60, full: false } });
  const s2 = A._load(tok); await tick();
  ok(s2.p === 105, 'still $105 after a lower server answer');
  // server down entirely (backend restart window): device value stays, GeckoTerminal fallback offline too
  A = B.boot(); const s3 = A._load(tok); await tick(); ok(s3.p === 105, 'still $105 with server and GeckoTerminal unreachable');
  // display: ATH shown as price x on-chain supply; % from ATH from the price
  const c = A._calc({ ...tok, price: 90, mc: 90e9 }, s2); ok(Math.round(c.ath) === 105e9 && Math.abs(c.pct - 14.2857) < 1e-3, 'MC display + pct');
}
// --- server value raises it and is saved for the next page load; nothing is invented before data ---
{
  const B = browser(); let A = B.boot({ server: { ok: true, athUsd: 250, full: true } });
  const tok = { id: 'MintBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBpump', price: 200, mc: 200e9, mcSupply: 1e9 };
  ok(A._calc(tok, A.state(tok)) === null, 'no ATH shown before a verified value exists');
  const s = A._load(tok); await tick(); ok(s.p === 250 && s.full === true, 'server ATH applied');
  A = B.boot(); ok(A.state(tok).p === 250, 'saved: next page load shows $250 instantly');
}
// --- multiple tokens + EVM/Solana keys ---
{
  const B = browser(); const A = B.boot();
  const sol1 = { id: 'MintCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCpump' }, sol2 = { id: 'mintccccccccccccccccccccccccccccccccccpump' };
  const evmA = { id: '0xAbCdEf0123456789aBcDeF0123456789AbCdEf01', chain: 'base' }, evmB = { id: '0xabcdef0123456789abcdef0123456789abcdef01', chain: 'base' };
  ok(A._key(sol1) !== A._key(sol2), 'Solana mints are case-sensitive (different tokens)');
  ok(A._key(evmA) === A._key(evmB) && A._key(evmA).startsWith('base:'), 'EVM addresses case-insensitive, keyed by chain');
  const x = A.state(sol1), y = A.state(evmA); x.p = 5; y.p = 7; ok(A.state(sol1).p === 5 && A.state(evmB).p === 7, 'independent per token');
}
// --- pure rule ---
{
  const A = browser().boot();
  ok(A._next(100, 80) === 100 && A._next(100, 105) === 105 && A._next(105, NaN) === 105 && A._next(null, 100) === 100, 'MAX rule');
  ok(A._hiOf([[100, 1, 5, 1, 2, 1], [200, 1, 0.5, 1, 2, 1]]).hi === 5, 'malformed candle ignored');
}
console.log(`ath tests ok (${n} checks)`);
