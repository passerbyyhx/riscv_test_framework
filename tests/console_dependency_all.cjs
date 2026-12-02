/* Aggregate dependency UI checks use saved evidence and mocked HTTP only. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const nodes = new Map();
class FakeNode {
  constructor(tag = 'div') { this.tagName = tag.toUpperCase(); this.children = []; this.attributes = {}; this.listeners = {}; this.dataset = {}; this.style = {}; this.value = ''; this.disabled = false; this.hidden = false; this.open = false; this.classList = {toggle() {}}; }
  set id(value) { this._id = value; nodes.set(value, this); } get id() { return this._id; }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return (this._text || '') + this.children.map(node => node.textContent || '').join(''); }
  set innerHTML(_value) { throw new Error('Aggregate evidence must remain safe text'); }
  setAttribute(key, value) { this.attributes[key] = String(value); if (key === 'id') this.id = value; if (key.startsWith('data-')) this.dataset[key.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase())] = String(value); }
  getAttribute(key) { return this.attributes[key] ?? null; } removeAttribute(key) { delete this.attributes[key]; }
  addEventListener(type, handler) { (this.listeners[type] ||= []).push(handler); }
  async dispatch(type, extra = {}) { await Promise.all((this.listeners[type] || []).map(handler => handler({target: this, currentTarget: this, preventDefault() {}, ...extra}))); }
  append(...children) { for (const child of children) { child.parentNode = this; this.children.push(child); } }
  replaceChildren(...children) { this._text = ''; this.children = []; this.append(...children); }
  contains(node) { return this === node || this.children.some(child => child.contains?.(node)); }
  focus() { document.activeElement = this; } showModal() { this.open = true; } close() { this.open = false; }
}
const get = id => { if (!nodes.has(id)) { const node = new FakeNode(); node.id = id; } return nodes.get(id); };
const document = {getElementById: get, createElement: tag => new FakeNode(tag), createTextNode: text => {const node = new FakeNode('#text'); node.textContent = text; return node;}, querySelectorAll: selector => selector === '[data-feature]' ? [...nodes.values()].filter(node => node.dataset.feature) : [], addEventListener() {}, body: new FakeNode('body')};
const window = {addEventListener() {}};
const source = fs.readFileSync(path.join(__dirname, '../web_console/static/app.js'), 'utf8');
const anchor = '  boot();\n})();'; assert.ok(source.includes(anchor));
vm.runInNewContext(source.replace(anchor, `
  window.AllDependencies = {state, applyFeatures, bindDependencyJob, discoverDependencyJobs, renderDependencies, maintenance, loadDependencyDetail, wire, initializeDefinitions,
    close: closeDependencyClear, confirm: confirmDependencyClear,
    setApi(fn) {api=fn;}, setLoadJobs(fn) {loadJobs=fn;}, setToast(fn) {toast=fn;}};
})();`), {document, window, Node: FakeNode, console, URLSearchParams});
const ui = window.AllDependencies; ui.wire();
const descendants = node => [node, ...node.children.flatMap(descendants)];
const visibleText = node => node.hidden || node.tagName === 'DETAILS' && !node.open ? '' : (node._text || '') + node.children.map(visibleText).join(' ');
const rows = () => descendants(get('dependency-result')).filter(node => node.dataset.dependencyProfile);
const oldTime = '2026-11-12T10:00:00Z', batchTime = '2026-11-12T10:01:00Z', laterTime = '2026-11-12T10:02:00Z';
const baseRows = () => [
  {profile: 'core', status: 'READY', owned: true, can_install: true, can_clear: true, clear_target: 'C:/Project/.venv', checks: [], operation: {action: 'check', status: 'COMPLETED'}},
  {profile: 'native', status: 'NOT_READY', owned: true, can_install: true, can_clear: true, clear_target: 'C:/Project/.toolchains/esp', missing: ['ninja'], checks: [], reason: 'Current native tools missing', operation: {action: 'check', status: 'COMPLETED'}},
  {profile: 'upstream', status: 'UNSUPPORTED', owned: null, can_install: false, can_clear: false, clear_target: null, checks: [], operation: {action: 'check', status: 'SKIPPED', reason: 'Unsupported on this platform'}},
  {profile: 'ui', status: 'READY', owned: null, can_install: false, can_clear: false, clear_target: null, checks: [], operation: {action: 'check', status: 'SKIPPED', reason: 'Launcher-managed environment'}},
];
const aggregate = (action = 'check', values = {}) => ({profile: 'all', action, status: 'NOT_READY', operation_status: 'COMPLETED', owned: null, can_install: true, can_clear: false, clear_target: null, results: baseRows(), ...values});
const job = (id, profile, result, created_at = batchTime, action = 'check') => ({id, kind: 'maintenance', status: 'COMPLETED', created_at, request: {action, profile}, ...(result ? {maintenance_result: result} : {})});
let calls = [], notices = [];
function reset(profile = 'all') {
  ui.close(); ui.state.dependencyProfiles.clear(); ui.state.jobs = []; ui.state.features = {all_dependencies: true}; calls = []; notices = [];
  get('dependency-profile').value = profile;
  ui.setToast(message => notices.push(message)); ui.setLoadJobs(async () => {});
  ui.setApi(async (url, options = {}) => { calls.push({url, options}); return {id: 'submitted-parent-job', kind: 'maintenance', status: 'QUEUED', created_at: laterTime, request: {profile: options.body?.profile, action: url.split('/').at(-1)}}; });
}
function bindBatch(result = aggregate(), id = 'aggregate-parent-job') {
  const entry = ui.bindDependencyJob('all', job(id, 'all', result, batchTime, result.action), result.action);
  entry.loaded = true; ui.renderDependencies(); return entry;
}
const tests = []; const test = (name, run) => tests.push([name, run]);

test('All dependencies is available while Core remains the initial selection', () => {
  const html = fs.readFileSync(path.join(__dirname, '../web_console/static/index.html'), 'utf8');
  const select = html.match(/<select id="dependency-profile">([\s\S]*?)<\/select>/)?.[1];
  assert.ok(select, 'the actual profile select exists');
  const allOption = select.match(/<option\b[^>]*value="all"[^>]*>All dependencies<\/option>/)?.[0];
  assert.ok(allOption && /data-feature="all_dependencies"/.test(allOption) && /\bhidden\b/.test(allOption) && /\bdisabled\b/.test(allOption), 'All is unavailable until the backend capability is known');
  const options = [...select.matchAll(/<option\b([^>]*)>([^<]*)<\/option>/g)];
  const selected = options.find(([, attributes]) => /\bselected\b/.test(attributes)) || options[0];
  assert.match(selected[1], /value="core"/);
  reset(); ui.renderDependencies();
  assert.equal(get('dependency-all-help').hidden, false);
  assert.match(get('dependency-all-help').textContent, /Select an individual profile.*clear/i);
});

test('an older backend cannot expose or submit aggregate work', async () => {
  reset(); const option = get('dependency-all-option'); option.dataset.feature = 'all_dependencies';
  ui.applyFeatures({all_dependencies: true}); assert.equal(option.hidden, false); assert.equal(option.disabled, false);
  ui.applyFeatures({}); assert.equal(option.hidden, true); assert.equal(option.disabled, true); assert.equal(get('dependency-profile').value, 'core');
  for (const action of ['check', 'install', 'clear']) { get('dependency-profile').value = 'all'; await ui.maintenance(action); }
  assert.equal(calls.length, 0); assert.equal(get('dependency-clear-dialog').open, false);
  assert.ok(notices.some(message => /available|support/i.test(message)));
});

test('aggregate results keep per-profile readiness, action and skipped reasons readable', () => {
  reset(); bindBatch();
  const output = visibleText(get('dependency-result')), actualRows = rows();
  assert.equal(actualRows.length, 4);
  assert.deepEqual(actualRows.map(row => row.dataset.dependencyProfile), ['core', 'native', 'upstream', 'ui']);
  for (const label of ['All dependencies', 'Core framework', 'Native board execution', 'Upstream ACT4', 'Console environment']) assert.ok(output.includes(label), label);
  assert.ok(output.includes('COMPLETED') && output.includes('NOT READY'), 'a completed parent does not invent READY');
  assert.ok(actualRows[1].textContent.includes('ninja') && actualRows[1].textContent.includes('Current native tools missing'));
  assert.ok(actualRows[2].textContent.includes('SKIPPED') && actualRows[2].textContent.includes('Unsupported on this platform'));
  assert.ok(actualRows[3].textContent.includes('Launcher-managed environment'));
  assert.ok(!output.includes('{') && !output.includes('aggregate-parent-job'), 'the primary view is a readable summary rather than JSON or job IDs');
  assert.ok(!output.includes('Exclusive ownership') && !output.includes('Clear permitted'), 'All is a set of profile results, not one claimed exclusive environment');
  assert.equal(JSON.parse(get('dependency-metadata-output').textContent).job_id, 'aggregate-parent-job');
  assert.equal(get('dependency-install').disabled, false); assert.equal(get('dependency-clear').disabled, true);
});

test('aggregate missing readiness lists failed checks separately from ownership policy', () => {
  reset();
  const result = aggregate('check', {results: baseRows().map(row => row.profile !== 'upstream' ? row : {...row, status: 'NOT_READY', reason: 'Shared container engines and images are never claimed as exclusive dependencies.', checks: [
    {argv: ['docker', 'info', '--format', '{{.OSType}}'], output: 'dockerDesktopLinuxEngine pipe unavailable <script>raw</script>', ok: false},
    {output: 'No installed upstream image is recorded', ok: false},
    {argv: ['docker', 'info', '--format', '{{.OSType}}'], output: 'same failed engine check', ok: false},
  ]})});
  bindBatch(result); const upstream = rows().find(row => row.dataset.dependencyProfile === 'upstream');
  assert.ok(upstream.textContent.includes('Not ready: Linux container engine; Upstream image.'), 'failed checks explain the actual unavailable capabilities without repeated names');
  assert.ok(upstream.textContent.includes('Policy: Shared container engines and images'));
  assert.ok(!upstream.textContent.includes('dockerDesktopLinuxEngine') && !upstream.textContent.includes('<script>') && !upstream.textContent.includes('{{.OSType}}'));
  assert.equal(JSON.parse(get('dependency-metadata-output').textContent).result.results[2].checks.length, 3, 'full evidence is retained under the one parent job');
});

test('All check and install submit exactly one real parent request; All clear never posts', async () => {
  for (const action of ['check', 'install']) {
    reset(); bindBatch(); await ui.maintenance(action);
    assert.equal(calls.length, 1); assert.equal(calls[0].url, '/api/dependencies/' + action);
    assert.equal(calls[0].options.body.profile, 'all');
  }
  reset(); bindBatch(); await ui.maintenance('clear'); await ui.confirm();
  assert.equal(calls.length, 0); assert.equal(get('dependency-clear-dialog').open, false);
  assert.ok(notices.some(message => /individual profile/i.test(message)));
  bindBatch(aggregate('check', {can_install: false})); assert.equal(get('dependency-install').disabled, true, 'no eligible missing dependencies means no aggregate install');
});

test('new aggregate evidence replaces stale individual readiness without fabricated jobs', () => {
  reset('native');
  const old = job('old-native-check', 'native', {profile: 'native', status: 'READY', owned: true, can_install: false, can_clear: true, clear_target: 'C:/Old'}, oldTime);
  ui.bindDependencyJob('native', old, 'check').loaded = true;
  bindBatch();
  const output = visibleText(get('dependency-result'));
  assert.ok(output.includes('NOT READY') && output.includes('Current native tools missing'));
  assert.ok(!output.includes('C:/Old'));
  assert.equal(ui.state.dependencyProfiles.get('native').jobId, 'old-native-check', 'projection does not create another backend job');
  assert.equal(JSON.parse(get('dependency-metadata-output').textContent).job_id, 'aggregate-parent-job');
  const later = job('new-native-check', 'native', {...baseRows()[1], status: 'READY', reason: 'New individual evidence'}, laterTime);
  ui.bindDependencyJob('native', later, 'check').loaded = true; ui.renderDependencies();
  assert.ok(visibleText(get('dependency-result')).includes('New individual evidence'));
  assert.equal(JSON.parse(get('dependency-metadata-output').textContent).job_id, 'new-native-check');
});

test('durable newer aggregate job blocks stale permissions before its detail arrives', () => {
  reset('core');
  const old = job('old-core-check', 'core', {...baseRows()[0], reason: 'Stale core readiness'}, oldTime);
  const current = job('new-all-install', 'all', null, batchTime, 'install');
  ui.state.jobs = [current, old]; ui.discoverDependencyJobs();
  const output = visibleText(get('dependency-result'));
  assert.ok(!output.includes('Stale core readiness') && output.includes('UNKNOWN'));
  assert.equal(get('dependency-install').disabled, true); assert.equal(get('dependency-clear').disabled, true);
  ui.state.dependencyProfiles.clear(); ui.discoverDependencyJobs();
  assert.equal(get('dependency-install').disabled, true); assert.equal(get('dependency-clear').disabled, true, 'rediscovery after a reload cannot restore old permission');
});

test('a completed individual row retains its readiness when another profile blocks the parent', async () => {
  reset('core'); const parent = bindBatch(); parent.job.status = 'BLOCKED'; ui.renderDependencies();
  const output = visibleText(get('dependency-result'));
  assert.ok(output.includes('BLOCKED') && output.includes('READY'));
  assert.equal(get('dependency-clear').disabled, false, 'the actual completed core row can authorize its individual confirmation');
  await ui.maintenance('clear'); assert.equal(get('dependency-clear-dialog').open, true);
  assert.equal(get('dependency-clear-target').textContent, 'C:/Project/.venv');
  ui.close(); assert.equal(calls.length, 0);
  parent.job.maintenance_result.results[0].operation.status = 'NOT_RUN'; ui.renderDependencies();
  assert.equal(get('dependency-clear').disabled, true, 'an unprocessed row cannot authorize clear even if malformed evidence claims READY');
});

test('aggregate cancellation and partial rows never infer readiness for unprocessed profiles', () => {
  reset();
  const result = aggregate('install', {status: 'CANCELLED', operation_status: 'CANCELLED', can_install: false, results: [{...baseRows()[0], operation: {action: 'install', status: 'SKIPPED', reason: 'Already READY'}}, {profile: 'native', status: 'NOT_RUN', operation: {action: 'install', status: 'NOT_RUN', reason: 'Cancelled before this profile'}}]});
  bindBatch(result);
  const actualRows = rows(); assert.equal(actualRows.length, 4);
  assert.ok(actualRows[1].textContent.includes('NOT RUN') && !actualRows[1].textContent.includes('READY'));
  assert.ok(actualRows[2].textContent.includes('UNKNOWN') && !actualRows[2].textContent.includes('READY'));
  assert.equal(get('dependency-install').disabled, true); assert.equal(get('dependency-clear').disabled, true);
});

test('an older parent response cannot overwrite a newer aggregate or its individual projection', async () => {
  reset('native'); const delayed = [];
  ui.bindDependencyJob('all', job('old-all-parent', 'all', null, oldTime), 'check');
  ui.setApi(url => new Promise(resolve => delayed.push({url, resolve})));
  const pending = ui.loadDependencyDetail('all');
  bindBatch(aggregate('check', {results: baseRows().map(row => row.profile === 'native' ? {...row, reason: 'Latest batch evidence'} : row)}), 'new-all-parent');
  for (const request of delayed) request.resolve(request.url.includes('/events') ? {events: []} : request.url.includes('/log?') ? {text: '', next_after: 0, has_more: false} : job('old-all-parent', 'all', aggregate('check', {results: baseRows().map(row => ({...row, reason: 'Stale parent response'}))}), oldTime));
  await pending;
  assert.equal(ui.state.dependencyProfiles.get('all').jobId, 'new-all-parent');
  assert.ok(visibleText(get('dependency-result')).includes('Latest batch evidence'));
  assert.ok(!visibleText(get('dependency-result')).includes('Stale parent response'));
});

test('selection changes do not submit work and All activity revokes a prior clear preview', async () => {
  reset('native'); bindBatch(); await ui.maintenance('clear');
  assert.equal(get('dependency-clear-dialog').open, true, 'individual confirmation may use authoritative parent subresult');
  ui.bindDependencyJob('all', {...job('running-all-parent', 'all', null, laterTime, 'install'), status: 'RUNNING'}, 'install');
  ui.renderDependencies(); await ui.confirm();
  assert.equal(get('dependency-clear-dialog').open, false); assert.equal(calls.length, 0);
  get('dependency-profile').value = 'all'; ui.setApi(async url => {calls.push({url}); return url.includes('/events') ? {events: []} : url.includes('/log?') ? {text: '', next_after: 0, has_more: false} : {...job('running-all-parent', 'all', null, laterTime, 'install'), status: 'RUNNING'};});
  await get('dependency-profile').dispatch('change');
  assert.ok(calls.every(call => !call.options?.method || call.options.method === 'GET'));
  assert.equal(get('dependency-clear').disabled, true);
});

(async () => {let failures = 0; for (const [name, run] of tests) {try {await run(); console.log('PASS ' + name);} catch (error) {failures++; console.error('FAIL ' + name + '\n' + error.stack);}} if (failures) process.exitCode = 1; else console.log('All dependency profile regressions passed');})();
