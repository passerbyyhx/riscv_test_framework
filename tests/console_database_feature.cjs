/* Exercise session-controlled database navigation without any HTTP server. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const nodes = new Map();
class FakeNode {
  constructor() { this.children = []; this.dataset = {}; this.hidden = false; this.value = ''; this.classList = {toggle() {}}; }
  set id(value) { this._id = value; nodes.set(value, this); }
  get id() { return this._id; }
  setAttribute(key, value) { this[key] = value; }
  removeAttribute(key) { delete this[key]; }
  addEventListener() {}
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
}
const get = id => { if (!nodes.has(id)) { const node = new FakeNode(); node.id = id; } return nodes.get(id); };
const nav = get('database-navigation'); nav.dataset = {view: 'database', feature: 'database'}; nav.hidden = true;
const option = get('database-source'); option.dataset.feature = 'database'; option.hidden = true;
const document = {
  getElementById: get, createElement: () => new FakeNode(), createTextNode: text => ({textContent: text}),
  querySelectorAll(selector) {
    if (selector === '[data-feature]') return [nav, option];
    if (selector === '.view') return [get('view-run'), get('view-database')];
    if (selector === '.nav-link') return [nav];
    return [];
  },
};
let enabled = false;
const window = {};
const location = {hash: '#database'};
const source = fs.readFileSync(path.join(__dirname, '../web_console/static/app.js'), 'utf8');
const anchor = '  boot();\n})();';
assert.ok(source.includes(anchor));
vm.runInNewContext(source.replace(anchor, `
  window.DatabaseUI = {state, session, showView, refreshAll,
    setLoaders(fn) {loadGroups = () => fn('groups'); loadDevices = () => fn('devices');
      loadJobs = () => fn('jobs'); loadReports = () => fn('reports');
      loadAssets = () => fn('assets'); loadConnections = () => fn('database');}};
})();`), {document, window, location, Node: FakeNode, URLSearchParams, console,
  fetch: async () => ({ok: true, json: async () => ({token: 'test', version: '0.2.2', features: {database: enabled}})})});

(async () => {
  const ui = window.DatabaseUI;
  const calls = [];
  ui.setLoaders(async name => { calls.push(name); });
  await ui.session();
  assert.equal(ui.state.features?.database, false, 'the frontend consumes the shared backend feature decision');
  assert.equal(nav.hidden, true);
  assert.equal(option.hidden, true);
  ui.showView('database');
  assert.equal(ui.state.currentView, 'run');
  assert.equal(location.hash, '#run');
  assert.equal(get('view-database').hidden, true);
  await ui.refreshAll();
  assert.equal(calls.includes('database'), false, 'default refresh never requests database connections');
  assert.equal(calls.length, 5, 'normal local console data still refreshes');

  enabled = true; await ui.session();
  assert.equal(nav.hidden, false);
  assert.equal(option.hidden, false);
  calls.length = 0; await ui.refreshAll();
  assert.ok(calls.includes('database'), 'explicit opt-in retains database UI support');
  ui.showView('database'); assert.equal(ui.state.currentView, 'database');
  enabled = false; await ui.session();
  assert.equal(ui.state.currentView, 'run', 'a disabled feature cannot leave its page active');

  const html = fs.readFileSync(path.join(__dirname, '../web_console/static/index.html'), 'utf8');
  assert.match(html, /<a\b[^>]*data-feature="database"[^>]*hidden[^>]*>/, 'database navigation starts hidden before the session request');
  assert.match(html, /<option\b[^>]*value="database"[^>]*data-feature="database"[^>]*hidden[^>]*>/);
  const reportsIntro = html.split('id="view-reports"')[1].split('<article')[0];
  assert.doesNotMatch(reportsIntro, /database/i, 'the default Reports description does not advertise a database feature');
  console.log('Database feature navigation and refresh regressions passed');
})().catch(error => { console.error(error); process.exitCode = 1; });
