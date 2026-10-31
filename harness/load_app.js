// Evaluate every inline script in document order, preserving declarations and wrappers.
// Browser event callbacks/timers are registered against inert stubs, never executed.
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const crypto = require('crypto');
const page = path.resolve(__dirname, '../app/fixed/index.html');
const html = fs.readFileSync(page, 'utf8');
function makeStub() {
  const fn = function () { return makeStub(); };
  return new Proxy(fn, {
    get(_t, prop) {
      if (prop === 'value') return '80';
      if (prop === 'textContent' || prop === 'innerHTML') return '';
      if (prop === 'checked') return false;
      if (prop === 'length') return 0;
      if (prop === 'style') return new Proxy({}, { get: () => '', set: () => true });
      if (prop === 'classList') return { add() {}, remove() {}, toggle() {}, contains() { return false; } };
      if (prop === 'dataset') return {};
      if (prop === Symbol.toPrimitive) return () => '';
      if (prop === 'then') return undefined; // not a thenable
      return makeStub();
    },
    set() { return true; },
    apply() { return makeStub(); },
  });
}

const documentStub = {
  getElementById: () => makeStub(),
  querySelector: () => makeStub(),
  querySelectorAll: () => [],
  createElement: () => makeStub(),
  createElementNS: () => makeStub(),
  addEventListener() {},
  removeEventListener() {},
  body: makeStub(),
  documentElement: makeStub(),
  head: makeStub(),
};

const sandbox = {
  document: documentStub,
  localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} },
  setTimeout: () => 0,
  clearTimeout: () => {},
  requestAnimationFrame: () => 0,
  console,
  Math, JSON, Date, parseInt, parseFloat, isFinite, isNaN,
  Array, Object, Number, String, Boolean, Infinity, NaN, undefined,
  Proxy, Symbol,
};
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
sandbox.navigator = { userAgent: 'node' };
sandbox.location = { href: '' };

vm.createContext(sandbox);


const scripts = [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi)];
if (!scripts.length) throw new Error('No page scripts found');
let inlineCount = 0;
const suppressed = [];
for (const [index, match] of scripts.entries()) {
  if (/\bsrc\s*=/i.test(match[1])) throw new Error('External script requires explicit loader support');
  if (/\btype\s*=\s*["']module["']/i.test(match[1])) throw new Error('Module script requires explicit loader support');
  let source = match[2];
  // These exact standalone page-init calls render an HTML table and load a demo
  // through that table. The stub DOM cannot represent its input rows. Suppress
  // only those calls; keep their functions and every later patch/declaration.
  source = source.replace(/^(renderHeader|autoLoadDemo)\(\);[ \t]*\r?$/gm,
    (call) => { suppressed.push(call.trim()); return '// headless page-init suppressed: ' + call; });
  vm.runInContext(source, sandbox, {filename: page + ':script-' + index});
  inlineCount++;
}
if (suppressed.length !== 2 || !suppressed.includes('renderHeader();') || !suppressed.includes('autoLoadDemo();')) {
  throw new Error('Page initialization changed; review suppressions');
}
sandbox.__loader = Object.freeze({page, inlineCount, suppressed,
  pageSha256: crypto.createHash('sha256').update(fs.readFileSync(page)).digest('hex')});
module.exports = sandbox;
