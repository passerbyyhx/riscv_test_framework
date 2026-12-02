/* Offline shared timestamp checks, including simulated browser display languages. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web_console/static/app.js'), 'utf8');
const anchor = '  boot();\n})();';

class FakeNode {
  constructor(tag) { this.tagName = String(tag).toUpperCase(); this.children = []; this.attributes = {}; }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return (this._text || '') + this.children.map(child => child.textContent).join(''); }
  append(...children) { this.children.push(...children); }
  setAttribute(key, value) { this.attributes[key] = String(value); }
  getAttribute(key) { return this.attributes[key] ?? null; }
  addEventListener() {}
}

const moments = [
  [new Date(2026, 10, 11, 3, 4, 5).toISOString(), '2026-11-11 03:04:05'],
  [new Date(2026, 0, 2, 0, 0, 7).toISOString(), '2026-01-02 00:00:07'],
  [new Date(2025, 11, 31, 23, 59, 59).toISOString(), '2025-12-31 23:59:59'],
];
for (const languageOutput of ['11月11日 上午03:04', '11/11/2026, 3:04 AM', '11.11.2026, 03:04']) {
  class LocalizedDate extends Date {
    toLocaleString() { return languageOutput; }
    toLocaleDateString() { return languageOutput; }
    toLocaleTimeString() { return languageOutput; }
  }
  const window = {};
  const document = {createElement: tag => new FakeNode(tag), createTextNode: text => { const node = new FakeNode('#text'); node.textContent = text; return node; }};
  vm.runInNewContext(source.replace(anchor, '  window.DateUI = {date, eventText, reportLibraryRow};\n})();'), {window, document, Node: FakeNode, Date: LocalizedDate, console});
  const ui = window.DateUI;
  for (const [iso, expected] of moments) {
    assert.equal(ui.date(iso), expected, 'browser display language never changes numeric local timestamp labels');
    assert.ok(ui.eventText({timestamp: iso, phase: 'compile', text: 'Build output'}).startsWith(`${expected} [`), 'event history uses the same shared date format');
    const report = {run_id: 'date-report', started_at: iso, status: 'PASS', counts: {passed: 1, scheduled: 1}};
    const row = ui.reportLibraryRow(report);
    assert.equal(row.children[1].textContent, expected, 'report list uses the same numeric local timestamp');
    assert.equal(row.children[1].children[0].getAttribute('datetime'), iso, 'the recorded ISO timestamp stays unchanged');
    assert.equal(report.started_at, iso);
  }
  for (const value of [null, undefined, '']) assert.equal(ui.date(value), 'Time not recorded');
  assert.equal(ui.date('invalid ISO value'), 'invalid ISO value', 'invalid evidence is not replaced with a fabricated timestamp');
}
console.log('Shared numeric local dates and multilingual display regressions passed');
