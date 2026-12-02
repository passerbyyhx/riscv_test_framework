/* Offline Activity behavior checks. No browser, service, device or real storage. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web_console/static/app.js'), 'utf8');
const anchor = '  boot();\n})();';
const flush = () => new Promise(resolve => setImmediate(resolve));

function harness(storage = new Map(), project = 'project-a', storageFailure = '') {
  const nodes = new Map(), calls = [];
  let jobs = [];
  class Node {
    constructor(tag = 'div') { this.tagName = tag.toUpperCase(); this.children = []; this.attributes = {}; this.dataset = {}; this.listeners = {}; this.style = {}; this.value = ''; this.hidden = false; this.disabled = false; this.open = false; this.classList = {toggle() {}}; }
    set id(value) { this._id = value; nodes.set(value, this); }
    get id() { return this._id; }
    set textContent(value) { this._text = String(value); this.children = []; }
    get textContent() { return (this._text || '') + this.children.map(child => child.textContent || '').join(''); }
    setAttribute(key, value) { this.attributes[key] = String(value); if (key === 'id') this.id = value; if (key.startsWith('data-')) this.dataset[key.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase())] = String(value); }
    getAttribute(key) { return this.attributes[key] ?? null; }
    removeAttribute(key) { delete this.attributes[key]; }
    append(...children) { for (const child of children) { child.parentNode = this; this.children.push(child); } }
    replaceChildren(...children) { this._text = ''; this.children = []; this.append(...children); }
    addEventListener(type, callback) { (this.listeners[type] ||= []).push(callback); }
    dispatch(type, extra = {}) { return Promise.all((this.listeners[type] || []).map(fn => fn({target: this, currentTarget: this, preventDefault() {}, ...extra}))); }
    contains(node) { return node === this || this.children.some(child => child.contains?.(node)); }
    querySelectorAll(selector) { return this.children.flatMap(child => [...(selector === 'button' && child.tagName === 'BUTTON' ? [child] : []), ...(child.querySelectorAll?.(selector) || [])]); }
    focus() { document.activeElement = this; }
    showModal() { this.open = true; }
    close() { this.open = false; }
    remove() { if (this.parentNode) this.parentNode.children = this.parentNode.children.filter(child => child !== this); }
    scrollIntoView() {}
  }
  const get = id => { if (!nodes.has(id)) { const node = new Node(); node.id = id; } return nodes.get(id); };
  const document = {getElementById: get, createElement: tag => new Node(tag), createTextNode: text => { const node = new Node('#text'); node.textContent = text; return node; }, querySelectorAll: () => [], documentElement: {dataset: {}}, addEventListener() {}};
  const window = {addEventListener() {}};
  const localStorage = {
    getItem(key) { if (storageFailure === 'read') throw Error('storage unavailable'); return storage.get(key) ?? null; },
    setItem(key, value) { if (storageFailure === 'write') throw Error('storage full'); storage.set(key, String(value)); },
  };
  vm.runInNewContext(source.replace(anchor, `
    window.JobsUI = {state, wire, renderJobs, loadJobs,
      setApi(fn) {api = fn;}};
  })();`), {document, window, localStorage, Node, location: {hash: '#run'}, URLSearchParams, console, setTimeout() {return 1;}, clearTimeout() {}});
  const ui = window.JobsUI;
  ui.setApi(async (url, options = {}) => {
    calls.push([url, options]);
    assert.ok(!options.method || options.method === 'GET', 'Activity hiding never sends a mutation or cancellation');
    if (url === '/api/health') return {project_fingerprint: project};
    if (url === '/api/jobs') return {jobs};
    if (url.includes('/events')) return {events: []};
    if (url.includes('/log?')) return {available: false, text: '', next_after: 0, has_more: false};
    return jobs.find(job => url.includes(job.id)) || {};
  });
  for (const id of ['jobs-status-filter', 'jobs-kind-filter', 'jobs-profile-filter', 'jobs-group-filter']) get(id).value = 'all';
  ui.wire();
  const rows = () => get('job-list').children.filter(node => node.tagName === 'BUTTON').map(node => node.textContent);
  const filter = async (field, value) => { const node = get(`jobs-${field}`); node.value = value; await node.dispatch(field === 'search' ? 'input' : 'change'); };
  return {ui, get, calls, storage, rows, filter, async load(value) { jobs = value; await ui.loadJobs(); }, setJobs(value) {jobs = value; ui.state.jobs = value; ui.renderJobs();}};
}

const fixtures = () => [
  {id: 'active-run', kind: 'run', status: 'RUNNING', title: 'Active native suite', created_at: '2026-11-11T10:04:00Z', request: {mode: 'native', groups: ['ADD'], boards: [{profile_id: 'xiao-esp32c6'}, {profile_id: 'waveshare-esp32c6'}]}},
  {id: 'failed-native', kind: 'run', status: 'ERROR', title: 'Failed native suite', created_at: '2026-11-11T10:03:00Z', request: {mode: 'native', groups: ['ADDI'], boards: [{profile_id: 'waveshare-esp32c6'}]}},
  {id: 'pass-native', kind: 'run', status: 'PASS', title: 'Full native suite', created_at: '2026-11-11T10:02:00Z', request: {mode: 'native', groups: ['AND', 'SLL'], boards: [{profile_id: 'xiao-esp32c6', snapshot: {name: 'XIAO ESP32-C6'}}]}},
  {id: 'checked-core', kind: 'maintenance', status: 'COMPLETED', created_at: '2026-11-11T10:01:00Z', request: {action: 'check', profile: 'core'}, maintenance_result: {status: 'READY'}},
  {id: 'unknown-worker', kind: 'run', status: 'UNKNOWN', reconciliation_required: true, created_at: '2026-11-11T10:00:00Z', request: {mode: 'native'}},
  {id: 'future-status', kind: 'run', status: 'UNRECOGNIZED', created_at: '2026-11-11T09:00:00Z', request: {mode: 'native'}},
];
const has = (h, id) => h.rows().some(text => text.includes(id));

(async () => {
  const storage = new Map(), h = harness(storage), jobs = fixtures();
  await h.load(jobs);
  assert.equal(h.get('jobs-filter-panel').hidden, true, 'the default Activity view keeps optional filters collapsed');
  assert.equal(h.get('jobs-filter-toggle').getAttribute('aria-expanded'), 'false');
  await h.get('jobs-filter-toggle').dispatch('click');
  assert.equal(h.get('jobs-filter-panel').hidden, false); assert.equal(h.get('jobs-filter-toggle').getAttribute('aria-expanded'), 'true');
  const optionValues = id => h.get(id).children.map(option => option.value);
  assert.deepEqual(optionValues('jobs-profile-filter'), ['all', 'core', 'waveshare-esp32c6', 'xiao-esp32c6'], 'profile choices come from maintenance and board requests');
  assert.deepEqual(optionValues('jobs-group-filter'), ['all', 'ADD', 'ADDI', 'AND', 'SLL'], 'instruction choices are distinct recorded groups');
  await h.filter('profile-filter', 'xiao-esp32c6'); await h.filter('group-filter', 'SLL');
  assert.equal(h.rows().length, 1); assert.ok(has(h, 'pass-native'), 'profile and instruction dropdowns combine without typing');
  assert.match(h.get('jobs-filter-toggle').textContent, /Filter.*2/);
  await h.get('jobs-clear').dispatch('click');
  assert.match(h.get('jobs-clear-description').textContent, /1 finished.*xiao-esp32c6.*SLL/, 'clear confirmation includes the exact selected dropdown scope');
  await h.get('jobs-clear-cancel').dispatch('click');
  const updated = [...jobs, {id: 'new-recorded-group', kind: 'run', status: 'PASS', request: {mode: 'native', groups: ['XOR'], boards: [{profile_id: 'new-board-profile'}]}}];
  h.setJobs(updated);
  assert.equal(h.get('jobs-profile-filter').value, 'xiao-esp32c6'); assert.equal(h.get('jobs-group-filter').value, 'SLL', 'polling keeps the selected dropdowns');
  assert.ok(optionValues('jobs-group-filter').includes('XOR')); assert.ok(optionValues('jobs-profile-filter').includes('new-board-profile'));
  h.setJobs(jobs);
  await h.get('jobs-clear-filters').dispatch('click');
  assert.equal(h.rows().length, 6); assert.match(h.get('jobs-filter-toggle').textContent, /Filter.*0/);
  for (const id of ['jobs-status-filter', 'jobs-kind-filter', 'jobs-profile-filter', 'jobs-group-filter']) assert.equal(h.get(id).value, 'all');
  assert.equal(h.get('jobs-search').value, '');
  await h.get('jobs-filter-toggle').dispatch('click'); assert.equal(h.get('jobs-filter-panel').hidden, true);
  await h.filter('status-filter', 'ERROR');
  assert.equal(h.rows().length, 1, 'status filtering shows only matching Activity jobs');
  assert.ok(has(h, 'failed-native'));
  await h.filter('status-filter', 'all'); await h.filter('kind-filter', 'maintenance');
  assert.equal(h.rows().length, 1); assert.ok(has(h, 'checked-core'));
  await h.filter('kind-filter', 'run'); await h.filter('status-filter', 'finished'); await h.filter('search', 'and');
  assert.equal(h.rows().length, 1, 'status, kind and case-insensitive group search combine'); assert.ok(has(h, 'pass-native'));
  await h.filter('search', 'not-present'); assert.equal(h.rows().length, 0); assert.equal(h.get('jobs-clear').disabled, true);
  await h.filter('search', ''); await h.filter('status-filter', 'all'); await h.filter('kind-filter', 'all');
  await h.get('jobs-clear').dispatch('click');
  assert.equal(h.get('jobs-clear-dialog').open, true); assert.match(h.get('jobs-clear-description').textContent, /3/);
  assert.match(h.get('jobs-clear-description').textContent, /filtered|matching/i);
  assert.match(h.get('jobs-clear-description').textContent, /reports.*logs|logs.*reports/i);
  assert.equal(storage.size, 0, 'opening confirmation does not persist a change'); assert.equal(h.rows().length, 6);
  await h.get('jobs-clear-cancel').dispatch('click'); assert.equal(h.get('jobs-clear-dialog').open, false); assert.equal(h.rows().length, 6);
  await h.get('jobs-clear').dispatch('click'); await h.get('jobs-clear-dialog').dispatch('cancel');
  assert.equal(h.get('jobs-clear-dialog').open, false, 'Escape/cancel closes confirmation without removing jobs'); assert.equal(h.rows().length, 6);
  assert.equal(storage.size, 0, 'neither cancellation path changes saved visibility');

  // Polling can finish new work while the modal is open; the approved snapshot alone is hidden.
  await h.get('jobs-clear').dispatch('click');
  jobs.push({id: 'finished-later', kind: 'run', status: 'PASS', request: {mode: 'native'}}); h.setJobs(jobs);
  const reports = [{run_id: 'preserved-report'}]; h.ui.state.reports = reports;
  await h.get('jobs-clear-confirm').dispatch('click'); await flush();
  assert.equal(h.get('jobs-clear-dialog').open, false);
  for (const id of ['failed-native', 'pass-native', 'checked-core']) assert.equal(has(h, id), false, `${id} was removed from Activity`);
  for (const id of ['active-run', 'unknown-worker', 'future-status', 'finished-later']) assert.ok(has(h, id), `${id} remains visible`);
  assert.equal(h.ui.state.jobs.length, 7, 'source jobs and their logs remain intact'); assert.equal(h.ui.state.reports, reports);
  assert.equal(storage.size, 1); assert.match([...storage.keys()][0], /project-a/);
  const restored = harness(storage); await restored.load(jobs); assert.equal(has(restored, 'pass-native'), false, 'hidden jobs stay hidden after browser reload');
  const savedVisibility = [...storage.values()][0];
  await restored.filter('profile-filter', 'xiao-esp32c6'); await restored.get('jobs-clear-filters').dispatch('click');
  assert.equal(has(restored, 'pass-native'), false, 'Clear filters never restores jobs hidden by Clear jobs'); assert.equal([...storage.values()][0], savedVisibility);
  const otherProject = harness(storage, 'project-b'); await otherProject.load(jobs); assert.ok(has(otherProject, 'pass-native'), 'another project never inherits hidden jobs');

  // A job that becomes active before confirmation must never be hidden.
  const changed = harness(); const moving = fixtures().slice(0, 3); await changed.load(moving);
  await changed.get('jobs-clear').dispatch('click'); moving[2].status = 'RUNNING'; changed.setJobs(moving);
  await changed.get('jobs-clear-confirm').dispatch('click'); assert.ok(has(changed, 'pass-native')); assert.equal(has(changed, 'failed-native'), false);
  const saved = new Map([[[...storage.keys()][0], JSON.stringify(['active-run', 'pass-native'])]]);
  const protectedActive = harness(saved); await protectedActive.load(fixtures()); assert.ok(has(protectedActive, 'active-run'), 'stored IDs never hide running work');

  const scoped = harness(); await scoped.load(fixtures()); await scoped.filter('status-filter', 'ERROR');
  await scoped.get('jobs-clear').dispatch('click'); assert.match(scoped.get('jobs-clear-description').textContent, /1 finished.*ERROR/);
  await scoped.get('jobs-clear-confirm').dispatch('click'); await scoped.filter('status-filter', 'all');
  assert.equal(has(scoped, 'failed-native'), false); assert.ok(has(scoped, 'pass-native')); assert.ok(has(scoped, 'checked-core'), 'clearing a filter never hides nonmatching completed work');

  const range = harness();
  const early = '2026-11-12T02:00:00Z', late = '2026-11-11T23:00:00-06:00';
  await range.load([{id: 'late', kind: 'run', status: 'PASS', created_at: late}, {id: 'early', kind: 'run', status: 'PASS', created_at: early}]);
  await range.get('jobs-clear').dispatch('click');
  const description = range.get('jobs-clear-description').textContent;
  const dates = description.match(/\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}/g);
  assert.equal(dates?.length, 2, 'confirmation retains both recorded range endpoints');
  assert.equal(Date.parse(dates[0].replace(' ', 'T')), Date.parse(early), 'confirmation starts with the earlier actual instant across mixed offsets');
  assert.equal(Date.parse(dates[1].replace(' ', 'T')), Date.parse(late), 'confirmation ends with the later actual instant across mixed offsets');

  for (const failure of ['read', 'write']) {
    const fallback = harness(new Map(), 'project-a', failure); await fallback.load(fixtures());
    await fallback.filter('status-filter', 'ERROR'); await fallback.get('jobs-clear').dispatch('click'); await fallback.get('jobs-clear-confirm').dispatch('click');
    assert.equal(has(fallback, 'failed-native'), false); assert.match(fallback.get('jobs-storage-notice').textContent, /session only/i, `${failure} failure is explicitly disclosed`);
    await fallback.load(fixtures()); assert.equal(has(fallback, 'failed-native'), false, 'fallback still works for the current session');
  }
  const html = fs.readFileSync(path.join(__dirname, '../web_console/static/index.html'), 'utf8');
  for (const id of ['jobs-filter-toggle', 'jobs-filter-panel', 'jobs-clear-filters', 'jobs-search', 'jobs-status-filter', 'jobs-kind-filter', 'jobs-profile-filter', 'jobs-group-filter', 'jobs-clear', 'jobs-clear-dialog', 'jobs-clear-confirm', 'jobs-clear-cancel']) assert.ok(html.includes(`id="${id}"`), `${id} is present in the real page`);
  assert.match(html, /<label for="jobs-search">Search jobs<\/label>/);
  for (const id of ['jobs-status-filter', 'jobs-kind-filter']) {
    const control = html.match(new RegExp(`<select id="${id}">([\\s\\S]*?)<\\/select>`));
    assert.ok(control && /<option value="all">All<\/option>/.test(control[1]), `${id} uses the concise All label`);
  }
  console.log('Activity filtering, confirmation and local visibility regressions passed');
})().catch(error => { console.error(error); process.exitCode = 1; });
