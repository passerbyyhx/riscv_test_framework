/* Offline report interactions exercise production UI without browser/device access. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const nodes = new Map();
class FakeNode {
  constructor(tag = 'div') { this.tagName = tag.toUpperCase(); this.children = []; this.attributes = {}; this.listeners = {}; this.value = ''; this.hidden = false; this.disabled = false; }
  set id(value) { this._id = value; nodes.set(value, this); } get id() { return this._id; }
  set textContent(v) { this._text = String(v); this.children = []; } get textContent() { return (this._text || '') + this.children.map(c => c.textContent).join(''); }
  setAttribute(k, v) { this.attributes[k] = String(v); if (k === 'id') this.id = v; }
  getAttribute(k) { return this.attributes[k] ?? null; }
  removeAttribute(k) { delete this.attributes[k]; }
  set download(v) { this.attributes.download = v; } get download() { return this.attributes.download; }
  append(...children) { for (const c of children) { c.parentNode = this; this.children.push(c); } }
  replaceChildren(...children) { this._text = ''; this.children = []; this.append(...children); }
  addEventListener(k, fn) { (this.listeners[k] ||= []).push(fn); }
  dispatch(k, extra = {}) { for (const fn of this.listeners[k] || []) fn({target: this, currentTarget: this, preventDefault() {}, ...extra}); }
  contains(n) { return n === this || this.children.some(c => c.contains?.(n)); }
  focus() { document.activeElement = this; } click() { if (this.tagName === 'A') downloads.push(this.download); this.dispatch('click'); }
  remove() { if (this.parentNode) this.parentNode.children = this.parentNode.children.filter(c => c !== this); }
  get options() { return this.children; }
  scrollIntoView() { this.scrolled = (this.scrolled || 0) + 1; }
}
const get = id => { if (!nodes.has(id)) { const n = new FakeNode(); n.id = id; } return nodes.get(id); };
const findNode = (node, id) => node?.id === id ? node : node?.children.map(child => findNode(child, id)).find(Boolean);
const document = {getElementById: id => id.startsWith('report-name-') ? findNode(nodes.get('report-list'), id) || null : get(id), createElement: tag => new FakeNode(tag), createTextNode: v => { const n = new FakeNode(); n.textContent = v; return n; }, body: new FakeNode(), listeners: {}, addEventListener(k, fn) { (this.listeners[k] ||= []).push(fn); }, dispatch(k, extra) { for (const fn of this.listeners[k] || []) fn(extra); }};
const window = {};
let fetches = [], downloads = [];
const source = fs.readFileSync(path.join(__dirname, '../web_console/static/app.js'), 'utf8');
vm.runInNewContext(source.replace('  boot();\n})();', `
  window.Test = {state, renderReport, renderCaseTable, renderReportLibrary, loadReports, openReport,
    wireReportControls: typeof wireReportControls === 'function' ? wireReportControls : undefined,
    wireReportLibraryControls: typeof wireReportLibraryControls === 'function' ? wireReportLibraryControls : undefined,
    reportName: typeof reportName === 'function' ? reportName : undefined,
    setApi(fn) {api = fn;}};
})();`), {document, window, Node: FakeNode, URLSearchParams, console, Date, setTimeout() {}, URL: {createObjectURL() {return 'blob:offline';}, revokeObjectURL() {}}, fetch: async url => {fetches.push(url); return {ok: true, headers: {get() {return ''; }}, blob: async () => ({})}; }});
const ui = window.Test;
const flush = () => new Promise(resolve => setImmediate(resolve));
const config = {groups: ['AND', 'SLL', 'ADDI'], boards: [{snapshot: {model: 'XIAO ESP32-C6'}}]};
const cases = Array.from({length: 205}, (_, i) => ({case_id: `case-${i}`, instruction: i % 2 ? 'AND' : 'ADDI', target_id: i % 3 ? 'board_1' : 'board_2', status: i % 5 ? 'PASS' : 'FAIL', actual: '18446744073709551615'}));
(async () => {
  assert.equal(typeof ui.wireReportControls, 'function', 'report controls have real event wiring');
  get('export-menu-wrap').append(get('export-menu-toggle'), get('export-menu'));
  get('export-menu').append(get('export-csv'), get('export-pdf'));
  ui.wireReportControls();
  get('case-filter-panel').hidden = true;
  ui.renderReport({run_id: 'abc123', configuration: config, started_at: '2026-11-12T05:21:32Z', status: 'PASS', cases}, 'abc123');
  const name = ui.reportName(ui.state.report);
  assert.ok(name.startsWith('XIAO_ESP32_C6_AND_SLL_ADDI_'), name);
  assert.ok(!name.includes('PASS') && /^[A-Za-z0-9_]+$/.test(name), 'name uses English/underscores, outcome stays in pill');
  assert.equal(get('report-detail-title').textContent, name);
  assert.ok(get('report-raw').textContent.includes('abc123'), 'original identity is retained');
  get('case-board-filter').value = 'board_1'; get('case-board-filter').dispatch('change');
  get('case-instruction-filter').value = 'AND'; get('case-instruction-filter').dispatch('change');
  get('case-failed-only').dispatch('click');
  const expected = cases.filter(c => c.target_id === 'board_1' && c.instruction === 'AND' && c.status === 'FAIL');
  assert.ok(get('case-page-label').textContent.startsWith(`${expected.length} matching cases`));
  assert.equal(get('case-table-body').children.length, expected.length);
  assert.equal(get('case-filter-toggle').textContent, 'Filter (3)');
  assert.ok(get('case-table-body').textContent.includes('18446744073709551615'), 'exact integers remain text');
  get('case-search').value = 'no-match'; get('case-search').dispatch('input');
  assert.ok(get('case-page-label').textContent.startsWith('0 matching cases'));
  get('case-filter-clear').dispatch('click');
  assert.equal(ui.state.casePage, 0); assert.equal(get('case-search').value, '');
  assert.ok(get('case-page-label').textContent.startsWith('205 matching cases'));
  get('case-next').dispatch('click'); assert.equal(ui.state.casePage, 1);
  get('case-status-filter').value = 'FAIL'; get('case-status-filter').dispatch('change'); assert.equal(ui.state.casePage, 0);
  get('case-filter-toggle').dispatch('click'); assert.equal(get('case-filter-panel').hidden, false);
  get('export-menu-toggle').dispatch('keydown', {key: 'ArrowDown'});
  assert.equal(get('export-menu').hidden, false); assert.equal(document.activeElement, get('export-csv'));
  get('export-csv').dispatch('keydown', {key: 'ArrowDown'}); assert.equal(document.activeElement, get('export-pdf'));
  document.dispatch('keydown', {key: 'Escape', preventDefault() {}});
  assert.equal(get('export-menu').hidden, true); assert.equal(document.activeElement, get('export-menu-toggle'));
  get('export-menu-toggle').dispatch('click'); assert.equal(document.activeElement, get('export-csv'), 'opening Export focuses the first format'); document.dispatch('pointerdown', {target: new FakeNode()}); assert.equal(get('export-menu').hidden, true);
  get('export-menu-toggle').dispatch('click'); get('export-csv').dispatch('click'); await flush();
  assert.ok(fetches[0].includes('report_id=abc123&format=csv')); assert.equal(get('export-menu').hidden, true);
  assert.equal(document.activeElement, get('export-menu-toggle'), 'closing an export must not strand focus in hidden content');
  assert.equal(downloads[0], `${name}_abc123.csv`, 'readable export name retains a short collision suffix');
  ui.renderReport({run_id: 'other', cases: [{case_id: 'one', status: 'ERROR'}]}, 'other');
  assert.equal(get('case-status-filter').value, ''); assert.equal(get('case-board-filter').value, '');
  ui.renderReport({cases: []}, ''); assert.equal(get('export-menu-toggle').disabled, true);
  ui.renderReport({provider: 'native', verification_scope: 'native_board', hardware_verified: false, counts: {executed: 1}, cases: [{case_id: 'real', status: 'PASS', measurement: {domain: 'hardware_counter', sample_count: 100}}]}, 'native');
  assert.ok(!get('report-detail-content').textContent.includes('does not establish real-hardware verification'), 'legacy aggregate false cannot negate recorded native evidence');
  assert.ok(get('report-detail-content').textContent.includes('Native board execution'));
  ui.renderReport({provider: 'demo', hardware_verified: false, cases: []}, 'demo');
  assert.ok(get('report-detail-content').textContent.includes('does not establish real-hardware verification'), 'offline demo remains clearly marked');
  ui.renderReport({cases: [{case_id: 'ns-only', status: 'PASS', measurement: {sample_count: 100, mean_ns: 12.5, sample_sd_ns: 3.875}}]}, 'ns');
  assert.ok(get('case-table-body').textContent.includes('12.5 ns'));
  assert.ok(get('case-table-body').textContent.includes('3.875 ns'), 'legacy nanosecond SD is displayed with its unit');

  // The library is a report-per-row table; only the readable name opens details.
  const library = [
    {run_id: 'native/current', source: 'run', sync_status: 'LOCAL ONLY', display_metadata: {...config, started_at: '2026-11-12T05:21:32Z'}, created_at: '2026-11-12T05:25:01Z', status: 'PASS', counts: {passed: 6710, scheduled: 6710}, case_count: 6710},
    {run_id: 'legacy-original/with-slash', source: 'run', display_metadata: {boards: [{name: 'Waveshare ESP32-C6'}], groups: ['AND']}, created_at: '2026-11-12T05:25:02Z', status: 'FAIL', counts: {PASS: 2, FAIL: 1}, case_count: 3},
    {run_id: 'imported-csv', source: 'csv', display_metadata: {boards: [{model: 'XIAO ESP32-C6'}], groups: ['ADDI']}, created_at: '2026-11-12T05:25:03Z', finished_at: '2026-11-12T05:25:04Z', status: 'PASS', counts: {passed: '18446744073709551615', scheduled: '18446744073709551615'}},
  ];
  ui.state.jobs = [{id: 'legacy-original/with-slash', started_at: '2026-11-12T05:20:00Z', request: {boards: [{name: 'Never infer this job board'}], groups: ['XOR']}}];
  ui.state.devices = [{name: 'Never infer the currently scanned board'}];
  ui.state.reports = library; ui.state.reportId = 'native/current'; ui.state.reportsHaveMore = false;
  ui.renderReportLibrary();
  const table = () => get('report-list').children.find(node => node.tagName === 'TABLE');
  const body = () => table()?.children.find(node => node.tagName === 'TBODY');
  assert.ok(table(), 'Report library presents an accessible table instead of report tiles');
  const head = table().children.find(node => node.tagName === 'THEAD');
  assert.deepEqual(head.children[0].children.map(node => node.textContent), ['Report', 'Started', 'Status', 'Cases', 'Source']);
  for (const cell of head.children[0].children) assert.equal(cell.getAttribute('scope'), 'col');
  assert.equal(body().children.length, 3);
  const startFailures = [];
  for (const [label, verify] of [
    ['summary-only reports use their recorded metadata start', () => assert.equal(body().children[0].children[1].children[0].getAttribute('datetime'), '2026-11-12T05:21:32Z')],
    ['the matching job supplies a missing recorded start', () => assert.equal(body().children[1].children[1].children[0].getAttribute('datetime'), '2026-11-12T05:20:00Z')],
    ['created and finished timestamps never become a fabricated start', () => assert.equal(body().children[2].children[1].textContent, 'Not recorded')],
    ['library filters begin collapsed', () => assert.equal(get('report-library-filter-panel').hidden, true)],
  ]) { try { verify(); } catch (error) { startFailures.push(label); console.error(`FAIL ${label}: ${error.message}`); } }
  assert.deepEqual(startFailures, [], 'recorded start and library filter regressions');
  for (const row of body().children) assert.equal(row.children.length, 5, 'each report occupies one five-column row');
  const first = body().children[0], firstName = first.children[0].children.find(node => node.tagName === 'BUTTON');
  assert.ok(firstName.textContent.startsWith('XIAO_ESP32_C6_AND_SLL_ADDI_'));
  assert.equal(firstName.getAttribute('aria-current'), 'true');
  assert.ok(first.children[0].textContent.includes('native/current'), 'the full original ID remains secondary text');
  assert.equal(first.children[2].textContent, 'PASS'); assert.equal(first.children[3].textContent, '6710 / 6710');
  assert.equal(first.children[4].textContent, 'Local run');
  assert.ok(!get('report-list').textContent.includes('LOCAL ONLY'), 'database synchronization labels do not leak into the ordinary source column');
  assert.equal(body().children[1].children[3].textContent, '2 / 3', 'legacy count keys and recorded case totals remain useful');
  assert.equal(body().children[2].children[3].textContent, '18446744073709551615 / 18446744073709551615', 'large exact counts remain text');
  assert.equal(body().children[2].children[4].textContent, 'Imported CSV');
  assert.match(first.children[1].textContent, /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/);
  assert.equal(Date.parse(first.children[1].textContent.replace(' ', 'T')), Date.parse('2026-11-12T05:21:32Z'), 'numeric Started label preserves the actual recorded instant in local time');
  assert.equal(get('report-library-filter-toggle').getAttribute('aria-expanded'), 'false');
  ui.wireReportLibraryControls();
  get('report-library-filter-toggle').dispatch('click'); assert.equal(get('report-library-filter-panel').hidden, false);
  const values = id => get(id).children.map(option => option.value);
  assert.deepEqual(values('report-library-board-filter'), ['', 'Waveshare ESP32-C6', 'XIAO ESP32-C6']);
  assert.deepEqual(values('report-library-instruction-filter'), ['', 'ADDI', 'AND', 'SLL'], 'group choices come from report metadata, never the current device or job selection');
  get('report-library-status-filter').value = 'PASS'; get('report-library-status-filter').dispatch('change'); assert.equal(body().children.length, 2);
  get('report-source-filter').value = 'csv'; get('report-source-filter').dispatch('change');
  get('report-library-board-filter').value = 'XIAO ESP32-C6'; get('report-library-board-filter').dispatch('change');
  get('report-library-instruction-filter').value = 'ADDI'; get('report-library-instruction-filter').dispatch('change');
  assert.equal(body().children.length, 1); assert.ok(body().textContent.includes('imported-csv')); assert.equal(get('report-library-filter-toggle').textContent, 'Filter (4)');
  get('report-search').value = 'imported'; get('report-search').dispatch('input'); assert.equal(get('report-library-filter-toggle').textContent, 'Filter (5)');
  get('report-library-filter-toggle').dispatch('click'); assert.equal(get('report-library-filter-panel').hidden, true); assert.equal(get('report-library-filter-toggle').textContent, 'Filter (5)');
  get('report-library-filter-clear').dispatch('click'); assert.equal(body().children.length, 3); assert.equal(get('report-library-filter-toggle').textContent, 'Filter (0)');
  for (const id of ['report-library-status-filter', 'report-source-filter', 'report-library-board-filter', 'report-library-instruction-filter', 'report-search']) assert.equal(get(id).value, '');
  let opened = [];
  ui.setApi(async url => {opened.push(url); return {...library[1], cases: []};});
  first.dispatch('click'); await flush(); assert.equal(opened.length, 0, 'clicking table whitespace never opens an unrelated report');
  body().children[1].children[0].children.find(node => node.tagName === 'BUTTON').dispatch('click'); await flush();
  assert.deepEqual(opened, ['/api/report?report_id=legacy-original%2Fwith-slash']);
  assert.equal(ui.state.reportId, 'legacy-original/with-slash');
  assert.equal(body().children[1].children[0].children.find(node => node.tagName === 'BUTTON').getAttribute('aria-current'), 'true');
  assert.notEqual(body().children[0].children[0].children.find(node => node.tagName === 'BUTTON').getAttribute('aria-current'), 'true');

  const nameButton = id => body().children.find(row => row.children[0].textContent.includes(`ID: ${id}`))?.children[0].children.find(node => node.tagName === 'BUTTON');
  get('report-search').value = 'with-slash'; get('report-library-status-filter').value = 'FAIL'; get('report-library-board-filter').value = 'Waveshare ESP32-C6'; get('report-library-instruction-filter').value = 'AND'; ui.renderReportLibrary();
  const savedReports = ui.state.reports, savedFilters = ['report-search', 'report-source-filter', 'report-library-status-filter', 'report-library-board-filter', 'report-library-instruction-filter'].map(id => get(id).value);
  get('export-menu-toggle').dispatch('click');
  nameButton('legacy-original/with-slash').dispatch('click'); await flush();
  assert.equal(get('report-detail-card').hidden, true, 'clicking the selected report name collapses the entire detail card');
  assert.equal(ui.state.reportId, ''); assert.equal(ui.state.report, null); assert.equal(get('export-menu').hidden, true);
  assert.equal(ui.state.reports, savedReports); assert.deepEqual(['report-search', 'report-source-filter', 'report-library-status-filter', 'report-library-board-filter', 'report-library-instruction-filter'].map(id => get(id).value), savedFilters, 'closing preserves library search, filters and report data');
  assert.equal(document.activeElement, nameButton('legacy-original/with-slash'), 'close restores focus to the current name button after rerendering');
  const oldFocusedName = document.activeElement; ui.renderReportLibrary();
  assert.notEqual(document.activeElement, oldFocusedName); assert.equal(document.activeElement, nameButton('legacy-original/with-slash'), 'polling keeps focus on the replacement name button');
  nameButton('legacy-original/with-slash').dispatch('click'); await flush(); assert.equal(get('report-detail-card').hidden, false, 'a closed report opens again normally');
  ui.renderReportLibrary(); get('report-close').dispatch('click');
  assert.equal(get('report-detail-card').hidden, true, 'Close report collapses the entire card'); assert.equal(document.activeElement, nameButton('legacy-original/with-slash'));
  nameButton('legacy-original/with-slash').dispatch('click'); await flush();
  let finishLate;
  ui.setApi(() => new Promise(resolve => {finishLate = resolve;}));
  const waiting = ui.openReport('native/current'), pendingGeneration = ui.state.reportOpenGeneration;
  get('report-close').dispatch('click');
  assert.ok(ui.state.reportOpenGeneration > pendingGeneration); assert.equal(document.activeElement, get('report-search'), 'an opener absent from the filtered list falls back to Search reports');
  finishLate({...library[0], cases: []}); await waiting;
  assert.equal(get('report-detail-card').hidden, true, 'a late response cannot reopen a report after Close report'); assert.equal(ui.state.report, null); assert.equal(ui.state.reportId, '');
  assert.deepEqual(['report-search', 'report-source-filter', 'report-library-status-filter', 'report-library-board-filter', 'report-library-instruction-filter'].map(id => get(id).value), savedFilters);
  get('report-library-filter-clear').dispatch('click');
  ui.setApi(async url => ({...library.find(report => report.run_id === new URLSearchParams(url.split('?')[1]).get('report_id')), cases: []}));
  nameButton('native/current').dispatch('click'); await flush(); assert.equal(ui.state.reportId, 'native/current');
  nameButton('legacy-original/with-slash').dispatch('click'); await flush(); assert.equal(ui.state.reportId, 'legacy-original/with-slash'); assert.equal(get('report-detail-card').hidden, false, 'opening a different report remains supported');
  get('report-search').value = 'with-slash'; ui.renderReportLibrary(); assert.equal(body().children.length, 1); assert.ok(body().textContent.includes('legacy-original/with-slash'), 'secondary IDs remain searchable');
  get('report-search').value = ''; get('report-source-filter').value = 'csv'; ui.renderReportLibrary(); assert.equal(body().children.length, 1); assert.ok(body().textContent.includes('imported-csv'));
  get('report-source-filter').value = ''; get('report-search').value = 'no-library-match'; ui.renderReportLibrary();
  assert.ok(get('report-list').textContent.includes('No matching reports'));
  get('report-search').value = '';

  // Exercise retained history pagination with the real list renderer.
  const history = Array.from({length: 203}, (_, index) => ({run_id: `older-report-${index}`, source: 'run', status: 'PASS', case_count: 1, counts: {passed: 1}}));
  ui.state.reports = []; let offsets = [];
  ui.setApi(async url => { const params = new URLSearchParams(url.split('?')[1]); const offset = Number(params.get('offset')); offsets.push(offset); return {reports: history.slice(offset, offset + 200), has_more: offset + 200 < history.length}; });
  await ui.loadReports(); assert.equal(body().children.length, 200); assert.equal(get('reports-more').hidden, false);
  await ui.loadReports(true); assert.equal(body().children.length, 203); assert.equal(get('reports-more').hidden, true);
  await ui.loadReports(); assert.equal(body().children.length, 203); assert.ok(body().textContent.includes('older-report-202')); assert.deepEqual(offsets, [0, 0, 200, 0, 200]);
  const pendingLibrary = [];
  ui.setApi(() => new Promise(resolve => pendingLibrary.push(resolve)));
  const stale = ui.loadReports(), fresh = ui.loadReports();
  pendingLibrary[1]({reports: [{run_id: 'fresh-library', source: 'run', status: 'PASS'}], has_more: false}); await fresh;
  pendingLibrary[0]({reports: [{run_id: 'stale-library', source: 'run', status: 'ERROR'}], has_more: false}); await stale;
  assert.equal(body().children.length, 1); assert.ok(body().textContent.includes('fresh-library')); assert.ok(!body().textContent.includes('stale-library'), 'stale report refresh never replaces the newer list');
  const html = fs.readFileSync(path.join(__dirname, '../web_console/static/index.html'), 'utf8');
  for (const id of ['report-library-status-filter', 'report-source-filter', 'report-library-board-filter', 'report-library-instruction-filter']) {
    const control = html.match(new RegExp(`<select id="${id}">([\\s\\S]*?)<\\/select>`));
    assert.ok(control && /<option value="">All<\/option>/.test(control[1]), `${id} uses the shared All label`);
  }
  assert.match(html, /<label for="report-search">Search reports<\/label>/);
  assert.match(html, /<button[^>]*id="report-close"[^>]*>Close report<\/button>/);
  console.log('Report filters, names, export menu and evidence regressions passed');
})().catch(e => {console.error(e); process.exitCode = 1;});
