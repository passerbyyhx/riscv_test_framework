/* Offline progress rendering: no service, dependency install or device access. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const nodes = new Map();
class FakeNode {
  constructor(tag = 'div') {
    this.tagName = tag.toUpperCase(); this.children = []; this.attributes = {};
    this.listeners = {}; this.dataset = {}; this.style = {}; this.className = '';
    this.scrollTop = 0; this.scrollHeight = 1200; this.clientHeight = 200;
  }
  set id(value) { this._id = value; nodes.set(value, this); }
  get id() { return this._id; }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return (this._text || '') + this.children.map(child => child.textContent || '').join(''); }
  setAttribute(key, value) { this.attributes[key] = String(value); if (key === 'id') this.id = value; }
  getAttribute(key) { return this.attributes[key] ?? null; }
  addEventListener(type, handler) { (this.listeners[type] ||= []).push(handler); }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this._text = ''; this.children = []; this.append(...children); }
}
const document = {
  getElementById: id => nodes.get(id) || null,
  createElement: tag => new FakeNode(tag),
  createTextNode: value => { const node = new FakeNode('#text'); node.textContent = value; return node; },
};
for (const id of ['job-detail-title', 'cancel-job', 'job-detail']) {
  const node = new FakeNode(); node.id = id;
}
const window = {};
const source = fs.readFileSync(path.join(__dirname, '../web_console/static/app.js'), 'utf8');
const anchor = '  boot();\n})();';
assert.ok(source.includes(anchor), 'offline harness finds the boot boundary');
vm.runInNewContext(source.replace(anchor, `
  window.ProgressUI = {state, progressNode, eventText, loadJobDetail, setApi(fn) {api = fn;}};
})();`), {document, window, Node: FakeNode, URLSearchParams, console});
const ui = window.ProgressUI;
const caption = node => node.children[0].children[1].textContent;
const track = node => node.children[1];
const checks = [];
function test(name, run) { checks.push([name, run]); }

test('unknown progress events describe stage state without fictitious counts', () => {
  for (const total of [undefined, null, 0]) {
    const line = ui.eventText({sequence: 1, kind: 'stage_progress', phase: 'check_environment', current: 0, total, unit: 'operation', status: 'RUNNING'});
    assert.match(line, /\[Check Environment\] In progress$/);
    assert.doesNotMatch(line, /0\s*\/|\?|operation|total unknown/);
  }
  assert.match(ui.eventText({sequence: 2, kind: 'stage_progress', phase: 'check_environment', current: 0, total: null, unit: 'operation', status: 'COMPLETED'}), /Completed$/);
  assert.match(ui.eventText({sequence: 3, kind: 'stage_progress', phase: 'check_environment', current: 0, total: null, status: 'BLOCKED'}), /Blocked$/);
});

test('known build and case counts retain the actual numerator and denominator', () => {
  for (const [progress, expected] of [
    [{current: 0, total: 1100, unit: 'build_step'}, '0 / 1,100 build steps'],
    [{current: 391, total: 392, unit: 'case'}, '391 / 392 cases'],
    [{current: 115200, total: 115200, unit: 'sample'}, '115,200 / 115,200 samples'],
    [{current: 2, total: 4, unit: 'profile'}, '2 / 4 profiles'],
    [{current: 1, total: 1, unit: 'profile'}, '1 / 1 profile'],
  ]) {
    const node = ui.progressNode(progress, 'RUNNING', 'Compile');
    assert.equal(caption(node), expected);
    assert.equal(track(node).getAttribute('aria-valuenow'), String(Math.round(progress.current / progress.total * 100)));
    assert.ok(ui.eventText({sequence: 1, kind: 'stage_progress', phase: 'compile', status: 'RUNNING', ...progress}).endsWith(expected));
  }
});

test('indeterminate and terminal states do not invent a numerical percentage', () => {
  for (const progress of [{current: 0, total: null}, {current: 0, total: 0}, {current: 3, total: 10, indeterminate: true}, {current: null, total: 10}]) {
    const node = ui.progressNode(progress, 'RUNNING', 'Prepare');
    assert.equal(caption(node), 'In progress');
    assert.match(track(node).className, /indeterminate/);
    assert.equal(track(node).getAttribute('aria-valuenow'), null);
  }
  assert.equal(caption(ui.progressNode({}, 'COMPLETED')), 'Completed');
  assert.equal(caption(ui.progressNode({}, 'BLOCKED')), 'Blocked');
  assert.equal(caption(ui.progressNode({}, 'QUEUED')), 'Queued');
  assert.equal(caption(ui.progressNode({}, 'WAITING_RESOURCES')), 'Waiting for resources');
});

test('event messages stay literal and successful completion is not a blank error', () => {
  assert.ok(ui.eventText({sequence: 1, phase: 'compile', kind: 'log', text: '<svg onload=unsafe>'}).endsWith('<svg onload=unsafe>'));
  assert.match(ui.eventText({sequence: 2, phase: 'complete', kind: 'job_finished', status: 'PASS', error: null}), /Job Finished · Passed$/);
});

test('job detail separates current stage from recorded history and keeps scroll following', async () => {
  let current = 220;
  let sequence = 2;
  ui.state.selectedJob = 'progress-job';
  ui.setApi(async url => {
    if (url.includes('/events?')) {
      const after = Number(new URLSearchParams(url.split('?')[1]).get('after'));
      return {events: [
        {sequence: 1, kind: 'stage_progress', phase: 'preparation', status: 'RUNNING', current: 0, total: null, unit: 'operation'},
        {sequence, kind: 'stage_progress', phase: 'compile', status: 'RUNNING', current, total: 1100, unit: 'build_step'},
      ].filter(event => event.sequence > after)};
    }
    return {id: 'progress-job', status: 'RUNNING', phase: 'compile', progress: {current, total: 1100, unit: 'build_step'}, stages: [
      {phase: 'check_environment', status: 'COMPLETED', current: 0, total: null, unit: 'operation'},
      {phase: 'compile', status: 'RUNNING', current, total: 1100, unit: 'build_step'},
    ]};
  });
  await ui.loadJobDetail();
  const detail = nodes.get('job-detail');
  assert.ok(detail.textContent.includes('Current stage · Compile'));
  assert.ok(detail.textContent.includes('Event history'));
  assert.match(detail.textContent, /Earlier entries.*current progress.*above/);
  assert.ok(detail.textContent.includes('220 / 1,100 build steps'));
  assert.doesNotMatch(detail.textContent, /0\s*\/\s*\?|operation/);
  const hasClass = (node, name) => String(node.className || '').split(/\s+/).includes(name);
  const surfaces = detail.children.filter(node => hasClass(node, 'stage-list'));
  assert.equal(surfaces.length, 2, 'current and recorded-stage bars share the same responsive padding/border container');
  assert.ok(hasClass(surfaces[0], 'job-current-progress'));
  for (const stage of surfaces[1].children) {
    assert.ok(hasClass(stage.children[0], 'job-stage-header'), 'the dot belongs to the header rather than a column beside the bar');
    assert.ok(stage.children.some(node => hasClass(node, 'progress-block')), 'stage progress is a direct full-width row child');
    assert.ok(!stage.children.some(node => hasClass(node, 'stage-body')), 'the bar does not inherit the dot-column indentation');
  }
  const css = fs.readFileSync(path.join(__dirname, '../web_console/static/app.css'), 'utf8');
  assert.match(css, /\.job-stage-row\s*\{[^}]*display\s*:\s*block/, 'stage bars use a full-width block layout');
  assert.match(css, /\.job-current-progress\s*>\s*\.progress-block\s*\{[^}]*margin-top\s*:\s*0/, 'the shared container owns current-stage spacing');
  assert.match(css, /\.job-stage-header\s*\{[^}]*align-items\s*:\s*center/, 'stage headers center the status dot alongside the title');
  assert.match(css, /\.job-stage-header\s*>\s*\.stage-dot\s*\{[^}]*margin-top\s*:\s*0/, 'header dots reset the legacy top offset');
  let log = nodes.get('job-log-output');
  assert.equal(log.scrollTop, log.scrollHeight, 'first load follows newest events');
  log.scrollTop = 120;
  current = 440; sequence++;
  await ui.loadJobDetail();
  log = nodes.get('job-log-output');
  assert.equal(log.scrollTop, 120, 'polling leaves a reader browsing earlier entries in place');
  log.scrollTop = log.scrollHeight - log.clientHeight;
  current = 660; sequence++;
  await ui.loadJobDetail();
  log = nodes.get('job-log-output');
  assert.equal(log.scrollTop, log.scrollHeight, 'a reader at the bottom follows the new event');
  assert.ok(log.textContent.includes('660 / 1,100 build steps'));
});

(async () => {
  let failures = 0;
  for (const [name, run] of checks) {
    try { await run(); console.log(`PASS ${name}`); }
    catch (error) { failures++; console.error(`FAIL ${name}\n${error.stack}`); }
  }
  if (failures) process.exitCode = 1;
  else console.log(`Progress follow-up regressions passed (${checks.length} checks)`);
})();
