/* Offline behavior checks: no service, package install or device access. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const nodes = new Map();
class FakeNode {
  constructor(tag = 'div') { this.tagName = tag.toUpperCase(); this.children = []; this.attributes = {}; this.listeners = {}; this.dataset = {}; this.style = {}; this.value = ''; this.hidden = false; this.disabled = false; this.open = false; this.classList = {toggle() {}}; }
  set id(value) { this._id = value; nodes.set(value, this); }
  get id() { return this._id; }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return (this._text || '') + this.children.map(c => c.textContent || '').join(''); }
  set innerHTML(_value) { throw new Error('Tooltip content must use safe text nodes, never HTML parsing'); }
  setAttribute(key, value) { this.attributes[key] = String(value); if (key === 'id') this.id = value; if (key.startsWith('data-')) this.dataset[key.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase())] = value; }
  getAttribute(key) { return this.attributes[key] ?? null; }
  removeAttribute(key) { delete this.attributes[key]; }
  addEventListener(type, handler) { (this.listeners[type] ||= []).push(handler); }
  dispatch(type, extra = {}) { for (const handler of this.listeners[type] || []) handler({target: this, currentTarget: this, preventDefault() {}, ...extra}); }
  append(...children) { for (const child of children) { child.parentNode = this; this.children.push(child); } }
  replaceChildren(...children) { this._text = ''; this.children = []; this.append(...children); }
  contains(node) { return this === node || this.children.some(c => c.contains?.(node)); }
  focus() { document.activeElement = this; }
  remove() { if (this.parentNode) this.parentNode.children = this.parentNode.children.filter(c => c !== this); }
  querySelectorAll(selector) { return this.children.flatMap(c => [...(selector === 'button' && c.tagName === 'BUTTON' ? [c] : []), ...(c.querySelectorAll?.(selector) || [])]); }
  scrollIntoView() {}
  getBoundingClientRect() { return this.bounds || {left: 100, right: 124, top: 100, bottom: 124, width: 24, height: 24}; }
}
const get = id => { if (!nodes.has(id)) { const node = new FakeNode(); node.id = id; } return nodes.get(id); };
const document = {
  getElementById: get, createElement: tag => new FakeNode(tag), createTextNode: value => { const n = new FakeNode('#text'); n.textContent = value; return n; },
  querySelectorAll: () => [], documentElement: {dataset: {}, clientWidth: 390, clientHeight: 844}, body: new FakeNode('body'), listeners: {},
  addEventListener(type, fn) { (this.listeners[type] ||= []).push(fn); },
  dispatch(type, extra) { for (const fn of this.listeners[type] || []) fn(extra); },
};
const window = {listeners: {}, addEventListener() {}};
const location = {hash: '#dependencies'};
let timerId = 0;
const timers = new Map();
const fireTimers = () => { const callbacks = [...timers.values()]; timers.clear(); for (const callback of callbacks) callback(); };
const source = fs.readFileSync(path.join(__dirname, '../web_console/static/app.js'), 'utf8');
const anchor = '  boot();\n})();';
assert.ok(source.includes(anchor));
vm.runInNewContext(source.replace(anchor, `
  window.TestUI = {state, showView, renderJobs, maintenance, loadJobs,
    bindDependencyJob: typeof bindDependencyJob === 'function' ? bindDependencyJob : undefined,
    loadDependencyDetail: typeof loadDependencyDetail === 'function' ? loadDependencyDetail : undefined,
    renderDependencies: typeof renderDependencies === 'function' ? renderDependencies : undefined,
    initializeDefinitions: typeof initializeDefinitions === 'function' ? initializeDefinitions : undefined,
    helpTip: typeof helpTip === 'function' ? helpTip : undefined,
    setApi(fn) {api = fn;}};
})();`), {document, window, location, Node: FakeNode, URLSearchParams, console, setTimeout(fn) {const id = ++timerId; timers.set(id, fn); return id;}, clearTimeout(id) {timers.delete(id);}});
const ui = window.TestUI;
const flush = () => new Promise(resolve => setImmediate(resolve));
const html = fs.readFileSync(path.join(__dirname, '../web_console/static/index.html'), 'utf8');
const allText = node => node.textContent;

(async () => {
  assert.equal(typeof ui.initializeDefinitions, 'function', 'shared definitions initialize canonical page labels');
  ui.initializeDefinitions();
  ui.showView('run');
  assert.equal(get('run-title').textContent, 'Run tests');
  assert.equal(get('breadcrumb-current').textContent, 'Run tests');
  assert.equal(document.title, 'Run tests · RISC-V Tests');
  assert.equal(get('brand-title').textContent, 'RISC-V Tests', 'the brand label and page title share the application name');
  ui.showView('reports'); assert.equal(document.title, 'Reports · RISC-V Tests'); ui.showView('run');
  const brand = html.match(/<a class="brand"[^>]*>([\s\S]*?)<\/a>/);
  assert.ok(brand && /aria-labelledby="brand-title"/.test(brand[0]), 'the brand link is named by its visible single-line title');
  assert.match(brand[1], /<span id="brand-title" class="brand-title">RISC-V Tests<\/span>/);
  assert.ok(!brand[1].includes('brand-sub') && !brand[1].includes('<br'), 'the brand has no subtitle or forced line breaks');
  assert.match(brand[1], /class="brand-mark" aria-hidden="true"/, 'the RV mark remains decorative');
  assert.match(html, /<title>Run tests · RISC-V Tests<\/title>/);
  assert.ok(!/Build a test run\.|Connected devices\.|<h1[^>]*>[^<]*\.<\/h1>|EVIDENCE, NOT ASSUMPTIONS|↑ Import CSV/.test(html));
  assert.ok(html.includes('/static/tokens.css'));
  const css = fs.readFileSync(path.join(__dirname, '../web_console/static/app.css'), 'utf8');
  const tokens = fs.readFileSync(path.join(__dirname, '../web_console/static/tokens.css'), 'utf8');
  assert.ok(!/@media[^{}]*var\(/.test(css), 'responsive media queries remain valid CSS');
  for (const [, variable] of css.matchAll(/var\((--[\w-]+)/g)) assert.ok(tokens.includes(`${variable}:`), `design token ${variable} is declared`);
  for (const role of ['body-font-family', 'body-font-size', 'body-line-height', 'section-title-font-size', 'section-title-font-weight', 'control-font-family', 'control-font-size', 'control-height', 'sidebar-width', 'content-max-width']) {
    assert.ok(tokens.includes(`--${role}:`), `semantic design role ${role} is configurable`);
    assert.ok(css.includes(`var(--${role})`), `shared components consume semantic design role ${role}`);
  }

  const tip = ui.helpTip('Sample help', 'Timing samples remain separate for every case.');
  const trigger = tip.children[0], bubble = tip.children[1];
  assert.equal(trigger.getAttribute('aria-describedby'), bubble.id);
  assert.equal(bubble.getAttribute('role'), 'tooltip');
  assert.equal(bubble.children.length, 1, 'short help retains one readable paragraph');
  assert.equal(bubble.children[0].tagName, 'SPAN', 'tooltip paragraphs preserve the surrounding inline HTML content model');
  assert.equal(bubble.children[0].className, 'tooltip-paragraph');
  assert.equal(bubble.children[0].textContent, 'Timing samples remain separate for every case.');
  const richText = ui.helpTip('Literal input', '  First paragraph.\r\n \r\n<img src=x onerror=unsafe>\n\n\nLast <script>unsafe</script>  ').children[1];
  assert.deepEqual(richText.children.map(node => node.textContent), ['First paragraph.', '<img src=x onerror=unsafe>', 'Last <script>unsafe</script>']);
  assert.ok(richText.children.every(node => node.tagName === 'SPAN' && node.className === 'tooltip-paragraph' && node.children.length === 0), 'blank lines become paragraph blocks and markup remains literal text');
  const reviewedTips = ['run-mode', 'timing-repeats', 'parallel-run', 'reconnect-attempts', 'allow-reset', 'dependency-profile', 'dependency-states', 'dependency-check', 'dependency-install', 'dependency-clear'];
  for (const id of reviewedTips) {
    const wrapper = get(`${id}-help-control`).children[0], content = wrapper.children[1];
    assert.equal(wrapper.children[0].getAttribute('aria-describedby'), content.id, `${id} keeps its accessible description`);
    assert.ok(content.children.length >= 1 && content.children.every(node => node.tagName === 'SPAN' && node.className === 'tooltip-paragraph' && node.textContent.trim()), `${id} uses nonempty paragraph blocks`);
    assert.ok(content.children.every(node => node.textContent.split('\n').every(line => /^[^:]+:\s+\S/.test(line))), `${id} uses concise label-and-definition lines`);
  }
  const dependencyStates = get('dependency-states-help-control').children[0].children[1];
  assert.equal(dependencyStates.children.length, 5, 'overview, status definitions and each dependency action have their own paragraph');
  assert.match(dependencyStates.children[0].textContent, /^Task status: Worker state\.\nReadiness: Environment availability\.$/);
  const statusLines = dependencyStates.children[1].textContent.split('\n');
  assert.equal(statusLines.length, 3, 'each status definition is on its own line');
  for (const [index, label] of ['COMPLETED', 'BLOCKED', 'UNKNOWN'].entries()) assert.ok(statusLines[index].startsWith(`${label}: `));
  assert.match(statusLines[0], /check readiness separately/, 'worker completion does not claim environment readiness');
  for (const [index, label] of ['Check readiness', 'Install managed dependencies', 'Clear installed dependencies'].entries()) assert.ok(dependencyStates.children[index + 2].textContent.startsWith(`${label}:`));
  const clearHelp = get('dependency-clear-help-control').children[0].children[1];
  assert.equal(clearHelp.children.length, 2, 'permanent deletion and preserved data have separate paragraphs');
  assert.match(clearHelp.textContent, /profile.*exact.*path.*permanent deletion/);
  assert.match(clearHelp.textContent, /Scope: Exclusively owned.*\nPreserved: Reports, logs, device registrations, credentials and external SDKs/);
  trigger.dispatch('focus'); assert.equal(bubble.hidden, false);
  trigger.dispatch('keydown', {key: 'Escape'}); assert.equal(bubble.hidden, true);
  trigger.dispatch('click'); assert.equal(bubble.hidden, false);
  document.dispatch('pointerdown', {target: new FakeNode()}); assert.equal(bubble.hidden, true);
  trigger.dispatch('focus'); trigger.dispatch('click');
  assert.equal(bubble.hidden, false, 'a pointer click following focus pins the help open');
  trigger.dispatch('click'); assert.equal(bubble.hidden, true);
  trigger.bounds = {left: 120, right: 144, top: 100, bottom: 124, width: 24, height: 24};
  bubble.bounds = {left: 0, right: 273, top: 0, bottom: 80, width: 273, height: 80};
  tip.dispatch('pointerenter');
  assert.ok(Number.parseFloat(bubble.style.left) >= 12, 'mobile tooltip stays inside the left viewport edge');
  assert.ok(Number.parseFloat(bubble.style.left) + bubble.bounds.width <= 378, 'mobile tooltip stays inside the right viewport edge');
  document.activeElement = null;
  tip.dispatch('pointerleave');
  assert.equal(bubble.hidden, false, 'hover help stays open while crossing the gap');
  bubble.dispatch('pointerenter'); fireTimers();
  assert.equal(bubble.hidden, false, 'entering the tooltip cancels delayed close');
  document.dispatch('scroll', {target: bubble});
  assert.equal(bubble.hidden, false, 'scrolling long help content keeps the tooltip open');
  tip.dispatch('pointerleave'); fireTimers();
  assert.equal(bubble.hidden, true, 'leaving the connected help region eventually closes it');

  ui.state.jobs = Array.from({length: 7}, (_, i) => ({id: `job-${i}`, kind: 'maintenance', request: {action: 'check', profile: 'native'}, status: 'COMPLETED', created_at: '2026-11-11', maintenance_result: {status: 'NOT_READY', missing: ['gcc']}}));
  ui.renderJobs();
  const latest = get('latest-job-content');
  assert.equal(latest.children.length, 5);
  assert.ok(allText(latest).includes('native') && allText(latest).includes('gcc'));
  const firstButton = latest.children[0].querySelectorAll('button')[0];
  firstButton.focus(); ui.renderJobs();
  assert.equal(document.activeElement, firstButton, 'unchanged polling retains focused activity control');
  ui.state.jobs[0].status = 'RUNNING'; ui.renderJobs();
  assert.equal(document.activeElement, firstButton, 'changed polling retains focused activity control');
  ui.setApi(async url => url.includes('/events') ? {events: []} : {id: 'job-3', title: 'The requested activity', status: 'COMPLETED'});
  latest.children[3].querySelectorAll('button')[0].dispatch('click');
  await flush();
  assert.equal(ui.state.selectedJob, 'job-3');
  assert.equal(get('job-detail-title').textContent, 'The requested activity');
  location.hash = '#dependencies';
  get('latest-job-card').open = true; ui.renderJobs(); assert.equal(get('latest-job-card').open, true);
  ui.state.jobs = []; ui.renderJobs(); assert.ok(allText(latest).includes('No activities'));

  ui.state.currentView = 'dependencies'; ui.state.selectedJob = 'unrelated'; get('dependency-profile').value = 'native';
  let calls = [], complete = false;
  ui.setApi(async (url, options = {}) => {
    calls.push([url, options]);
    if (options.method === 'POST') return {id: 'dep-1', kind: 'maintenance', status: 'QUEUED', request: {action: 'check', profile: 'native'}};
    if (url === '/api/jobs') return {jobs: [{id: 'dep-1', kind: 'maintenance', status: complete ? 'COMPLETED' : 'RUNNING', request: {action: 'check', profile: 'native'}}]};
    if (url.includes('/events')) return {events: [{sequence: 1, kind: 'output', text: '<script>unsafe</script>'}]};
    if (url.includes('/log?')) return {text: '<svg onload=unsafe>', after: 0, next_after: 19, has_more: false, available: true};
    return {id: 'dep-1', status: complete ? 'COMPLETED' : 'RUNNING', request: {action: 'check', profile: 'native'}, ...(complete ? {maintenance_result: {status: 'NOT_READY', missing: ['gcc'], reason: 'No compiler', owned: false, can_install: true, can_clear: false, paths: {sdk: 'C:/sdk'}}} : {})};
  });
  await ui.maintenance('check');
  assert.equal(ui.state.currentView, 'dependencies'); assert.equal(location.hash, '#dependencies');
  assert.equal(ui.state.selectedJob, 'unrelated');
  assert.equal(get('dependency-check').disabled, true);
  complete = true; await ui.loadJobs();
  assert.ok(allText(get('dependency-result')).includes('NOT READY'));
  assert.ok(allText(get('dependency-result')).includes('COMPLETED'));
  assert.ok(allText(get('dependency-result')).includes('No compiler'));
  assert.ok(allText(get('dependency-result')).includes('C:/sdk'));
  assert.ok(allText(get('dependency-result')).includes('<svg onload=unsafe>'));
  assert.equal(get('dependency-check').disabled, false);
  assert.equal(get('dependency-install').disabled, false);
  assert.equal(get('dependency-clear').disabled, true);
  assert.equal(calls.filter(([, opts]) => opts.method === 'POST').length, 1, 'polling never starts another action');
  assert.ok(calls.some(([url]) => url.includes('source=diagnostics')));
  assert.ok(calls.some(([url]) => url.includes('source=worker')));

  get('dependency-profile').value = 'ui'; ui.renderDependencies();
  assert.ok(!allText(get('dependency-result')).includes('No compiler'), 'profile switch does not show another profile result');
  assert.equal(get('dependency-install').disabled, true); assert.equal(get('dependency-clear').disabled, true);
  get('dependency-profile').value = 'native'; ui.renderDependencies();
  assert.ok(allText(get('dependency-result')).includes('No compiler'));

  // An old job response must not overwrite a newer job attached to the same profile.
  ui.state.dependencyProfiles.clear();
  const pendingOld = [];
  ui.setApi(url => new Promise(resolve => pendingOld.push([url, resolve])));
  ui.bindDependencyJob('native', {id: 'old-job', status: 'RUNNING', request: {action: 'check', profile: 'native'}}, 'check');
  const staleLoad = ui.loadDependencyDetail('native');
  ui.bindDependencyJob('native', {id: 'new-job', status: 'RUNNING', request: {action: 'check', profile: 'native'}}, 'check');
  const cursors = [];
  ui.setApi(async url => {
    if (url.includes('/events')) return {events: []};
    if (url.includes('/log?')) {
      const params = new URLSearchParams(url.split('?')[1]);
      const cursor = Number(params.get('after')); cursors.push(cursor);
      return {text: cursor === 0 ? 'first ' : 'second', next_after: cursor === 0 ? 6 : 12, available: true, has_more: cursor === 0};
    }
    return {id: 'new-job', status: 'COMPLETED', request: {action: 'check', profile: 'native'}, maintenance_result: {status: 'READY', reason: 'Latest evidence', can_install: false, can_clear: true}};
  });
  await ui.loadDependencyDetail('native');
  await ui.loadDependencyDetail('native');
  for (const [url, resolve] of pendingOld) resolve(url.includes('/events') ? {events: []} : url.includes('/log?') ? {text: 'stale output', next_after: 12, has_more: false} : {id: 'old-job', status: 'ERROR', maintenance_result: {status: 'NOT_READY', reason: 'Stale evidence'}});
  await staleLoad;
  assert.equal(ui.state.dependencyProfiles.get('native').jobId, 'new-job');
  assert.ok(allText(get('dependency-result')).includes('Latest evidence'));
  assert.ok(!allText(get('dependency-result')).includes('Stale evidence'));
  assert.ok(allText(get('dependency-result')).includes('first second'), 'chunked full logs append through the terminal job');
  assert.deepEqual(cursors, [0, 0, 6, 6]);

  // Failed read-only refresh retains evidence and resumes at the previous log cursors.
  const tracked = ui.state.dependencyProfiles.get('native');
  tracked.loaded = false;
  ui.setApi(async () => {throw new Error('Disconnected');});
  await ui.loadDependencyDetail('native');
  assert.ok(allText(get('dependency-result')).includes('Disconnected'));
  assert.ok(allText(get('dependency-result')).includes('first second'));
  let resumedAt;
  ui.setApi(async url => {
    if (url.includes('/events')) return {events: []};
    if (url.includes('/log?')) { resumedAt = Number(new URLSearchParams(url.split('?')[1]).get('after')); return {text: '', next_after: 12, has_more: false, available: true}; }
    return {id: 'new-job', status: 'COMPLETED', maintenance_result: {status: 'READY', reason: 'Reconnected', can_install: false, can_clear: true}};
  });
  await ui.loadDependencyDetail('native');
  assert.equal(resumedAt, 12);
  assert.ok(!allText(get('dependency-result')).includes('Disconnected'));
  assert.ok(allText(get('dependency-result')).includes('Reconnected'));

  // Truncation/replacement signals discard the old stream and resume from zero.
  tracked.loaded = false;
  ui.setApi(async url => {
    if (url.includes('/events')) return {events: []};
    if (url.includes('/log?')) return {reset: true, text: '', next_after: 0, available: true, has_more: true};
    return {id: 'new-job', status: 'COMPLETED', maintenance_result: {status: 'READY'}};
  });
  await ui.loadDependencyDetail('native');
  assert.ok(!allText(get('dependency-result')).includes('first second'), 'replaced log never keeps stale output');
  const resetCursors = [];
  ui.setApi(async url => {
    if (url.includes('/events')) return {events: []};
    if (url.includes('/log?')) { resetCursors.push(Number(new URLSearchParams(url.split('?')[1]).get('after'))); return {text: 'replacement stream', next_after: 18, has_more: false, available: true}; }
    return {id: 'new-job', status: 'COMPLETED', maintenance_result: {status: 'READY'}};
  });
  await ui.loadDependencyDetail('native');
  assert.deepEqual(resetCursors, [0, 0]);
  assert.ok(allText(get('dependency-result')).includes('replacement stream'));

  // A submission in another profile must lock conflicting buttons immediately.
  const core = ui.bindDependencyJob('core', {id: 'core-ready', status: 'COMPLETED', maintenance_result: {status: 'READY', can_install: true, can_clear: true}}, 'check');
  core.loaded = true;
  tracked.submitting = true; tracked.pendingAction = 'install';
  get('dependency-profile').value = 'core'; ui.state.jobs = []; ui.renderDependencies();
  assert.equal(get('dependency-check').disabled, true, 'a pending environment change blocks checks across profiles');
  assert.equal(get('dependency-install').disabled, true, 'a pending operation blocks other environment changes');
  assert.equal(get('dependency-clear').disabled, true);

  console.log('Console 0.2.2 titles, tooltips, latest activities and dependency isolation regressions passed');
})().catch(error => {console.error(error); process.exitCode = 1;});
