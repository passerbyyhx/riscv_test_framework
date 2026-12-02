/* Offline dependency summaries and CSS contrast; never run a dependency probe. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const nodes = new Map();
const absentIds = new Set();
class FakeNode {
  constructor(tag = 'div') { this.tagName = tag.toUpperCase(); this.children = []; this.attributes = {}; this.value = ''; this.hidden = false; this.disabled = false; this.open = false; this.scrollTop = 0; }
  set id(value) { this._id = value; nodes.set(value, this); } get id() { return this._id; }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return (this._text || '') + this.children.map(child => child.textContent || '').join(''); }
  set innerHTML(value) { throw Error(`Unsafe HTML assignment: ${value}`); }
  setAttribute(name, value) { this.attributes[name] = String(value); if (name === 'id') this.id = value; }
  getAttribute(name) { return this.attributes[name] ?? null; }
  addEventListener() {}
  append(...children) { for (const child of children) { child.parentNode = this; this.children.push(child); } }
  replaceChildren(...children) { this._text = ''; this.children = []; this.append(...children); }
  focus() { document.activeElement = this; }
}
const get = id => { if (absentIds.has(id)) return null; if (!nodes.has(id)) { const node = new FakeNode(); node.id = id; } return nodes.get(id); };
const document = {getElementById: get, createElement: tag => new FakeNode(tag), createTextNode: value => { const node = new FakeNode('#text'); node.textContent = value; return node; }, querySelectorAll: () => [], addEventListener() {}};
const window = {addEventListener() {}};
const source = fs.readFileSync(path.join(__dirname, '../web_console/static/app.js'), 'utf8');
const anchor = '  boot();\n})();';
assert.ok(source.includes(anchor));
vm.runInNewContext(source.replace(anchor, `
  window.DependencyChecks = {state, bindDependencyJob, renderDependencies, initializeDefinitions};
})();`), {document, window, Node: FakeNode, console});
const ui = window.DependencyChecks;
const descendants = node => [node, ...node.children.flatMap(descendants)];
const visibleText = node => node.hidden || node.tagName === 'DETAILS' && !node.open ? '' : (node._text || '') + node.children.map(visibleText).join(' ');
const hasClass = (node, value) => String(node.className || '').split(/\s+/).includes(value);
function render(checks, facts = {}) {
  get('dependency-profile').value = 'core';
  ui.bindDependencyJob('core', {id: 'summary-job', status: 'COMPLETED', request: {action: 'check', profile: 'core'}, maintenance_result: {status: 'READY', can_install: false, can_clear: true, ...facts, checks}}, 'check');
  ui.renderDependencies();
  return descendants(get('dependency-result')).filter(node => hasClass(node, 'validation-row'));
}
const failures = [];
function test(name, action) {
  try { action(); console.log(`PASS ${name}`); }
  catch (error) { failures.push(name); console.error(`FAIL ${name}: ${error.message}`); }
}
// Shapes mirror toolchains.manager.probe/doctor; fixtures are inert saved evidence.
const python = 'C:\\Projects\\RISC-V\\.venv\\Scripts\\python.exe';
const versions = {'PyYAML': '6.0.3', pyserial: '3.5', reportlab: '4.5.1', pillow: '13.0.0', 'charset-normalizer': '3.5.2'};
const packageCheck = {argv: [python, '-c', "import importlib.metadata,json;print(json.dumps({n:importlib.metadata.version(n) for n in ['PyYAML', 'pyserial', 'reportlab', 'pillow', 'charset-normalizer']}))"], ok: true, returncode: 0, stdout: JSON.stringify(versions), stderr: '', timeout: false, output: JSON.stringify(versions), versions};
test('Python packages show package names and versions instead of executable code or JSON', () => {
  const [row] = render([packageCheck]);
  const summary = visibleText(row);
  assert.ok(summary.includes('Python packages'));
  for (const [name, version] of Object.entries(versions)) assert.ok(summary.includes(name) && summary.includes(version));
  assert.ok(!summary.includes('importlib.metadata') && !summary.includes(python) && !summary.includes('{'));
  const details = descendants(row).find(node => node.tagName === 'DETAILS');
  assert.ok(details && !details.open && details.children[0].textContent === 'Technical details');
  const saved = JSON.parse(descendants(details).find(node => node.tagName === 'PRE').textContent);
  assert.deepEqual(saved, packageCheck, 'raw argv, stdout, stderr and version evidence stay available');
});
test('Python version keeps installed and required values distinct on a mismatch', () => {
  const [row] = render([{argv: [python, '-c', 'import platform; print(platform.python_version())'], output: '3.12.11', stdout: '3.12.11\n', stderr: '', ok: false, expected_version: '3.12.12'}]);
  const summary = visibleText(row);
  assert.ok(summary.includes('Python version') && summary.includes('3.12.11') && summary.includes('3.12.12'));
  assert.ok(summary.includes('Installed:') && summary.includes('Required:') && summary.includes('NOT READY'));
  assert.ok(!summary.includes('platform.python_version') && !summary.includes(python));
});
test('package output is parsed as data when a legacy check has no versions field', () => {
  const {versions: omitted, ...check} = packageCheck;
  const [row] = render([check]);
  const summary = visibleText(row);
  assert.ok(summary.includes('Python packages') && summary.includes('PyYAML: 6.0.3'));
  assert.ok(!summary.includes('importlib.metadata') && !summary.includes('{'));
});
test('SDK and common native tools have readable names and concise version information', () => {
  const checks = [
    {argv: [python, 'C:\\SDK\\tools\\idf.py', '--version'], code: 'SDK_VERSION', output: 'ESP-IDF v6.1', expected_version: '6.1', ok: true},
    {argv: ['cmake', '--version'], code: 'TOOL_PROBE', output: 'cmake version 3.30.2\n\nCMake suite maintained and supported by Kitware.', ok: true},
    {argv: ['ninja', '--version'], code: 'TOOL_PROBE', output: '1.12.1', ok: true},
    {argv: ['riscv32-esp-elf-gcc', '--version'], code: 'TOOL_PROBE', output: 'riscv32-esp-elf-gcc (crosstool-NG esp-14.2.0_20241119) 14.2.0\nCopyright 2024 Free Software Foundation.', ok: true},
    {argv: [python, '-m', 'esptool', 'version'], code: 'TOOL_PROBE', output: 'esptool.py v5.1.0\n5.1.0', ok: true},
    {argv: [python, '-c', 'import serial,reportlab; print(serial.VERSION, reportlab.Version)'], output: '3.5 4.5.1', ok: true},
    {argv: [python, 'C:\\SDK\\tools\\idf_tools.py', 'check'], code: 'SDK_TOOLS_CHECK', output: 'Checking for installed tools...\nAll tools are available.\n<raw diagnostic>', ok: true},
  ];
  const rows = render(checks);
  for (const [index, name, version] of [[0, 'ESP-IDF version', '6.1'], [1, 'CMake version', '3.30.2'], [2, 'Ninja version', '1.12.1'], [3, 'RISC-V compiler version', '14.2.0'], [4, 'esptool version', '5.1.0'], [5, 'Python packages', '4.5.1'], [6, 'ESP-IDF tools', 'available']]) {
    assert.ok(visibleText(rows[index]).includes(name), name);
    assert.ok(visibleText(rows[index]).includes(version), `${name} keeps version/result`);
    assert.ok(!visibleText(rows[index]).includes(python));
  }
  assert.ok(!visibleText(rows[1]).includes('Kitware') && !visibleText(rows[3]).includes('Copyright'));
  assert.ok(!visibleText(rows[6]).includes('<raw diagnostic>'));
});
test('SDK identity and tool layout remain separate from readiness verification', () => {
  const identity = {executable: python, prefix: 'C:\\Projects\\RISC-V\\.venv'};
  const rows = render([
    {argv: [python, '-c', "import json,sys; print(json.dumps({'executable':sys.executable,'prefix':sys.prefix}))"], code: 'SDK_PYTHON_PROBE', output: JSON.stringify(identity), ok: true},
    {code: 'TOOL_LAYOUT', tool: 'ninja', installed_versions: ['1.12.1'], expected_version: '1.12.1', readiness_verified: false, ok: true},
  ]);
  assert.ok(visibleText(rows[0]).includes('SDK Python environment'));
  assert.ok(visibleText(rows[0]).includes('Interpreter:') && visibleText(rows[0]).includes('Environment:'));
  assert.ok(!visibleText(rows[0]).includes('json.dumps') && !visibleText(rows[0]).includes('{'));
  assert.ok(visibleText(rows[1]).includes('Ninja installation') && visibleText(rows[1]).includes('Installed versions: 1.12.1'));
  assert.ok(visibleText(rows[1]).includes('Readiness requires SDK export/check.'));
});
test('unknown checks use generic copy and preserve literal command/output in collapsed details', () => {
  const check = {argv: ['C:\\Unknown\\probe.exe', '--dump', '<img src=x onerror=unsafe>'], stdout: '<script>unsafe()</script>', stderr: 'literal <b>error</b>', output: '<script>unsafe()</script>', ok: false, returncode: 7};
  const [row] = render([check]);
  assert.ok(visibleText(row).includes('Environment check') && visibleText(row).includes('NOT READY'));
  assert.ok(!visibleText(row).includes('probe.exe') && !visibleText(row).includes('<script>'));
  const details = descendants(row).find(node => node.tagName === 'DETAILS');
  const raw = descendants(details).find(node => node.tagName === 'PRE');
  assert.deepEqual(JSON.parse(raw.textContent), check);
  assert.ok(!descendants(row).some(node => ['IMG', 'SCRIPT', 'B'].includes(node.tagName)), 'command and output are always text');
});

test('upstream checks name Linux engine, recorded image and container tools without raw errors', () => {
  const checks = [
    {argv: ['docker', 'info', '--format', '{{.OSType}}'], output: 'dockerDesktopLinuxEngine: pipe unavailable; raw engine diagnostic', ok: false},
    {output: 'No installed upstream image is recorded', ok: false},
    {argv: ['docker', 'run', '--rm', '--pull=never', 'example-image', 'riscv64-unknown-elf-gcc', '--version'], output: 'raw container diagnostic', ok: false},
    {code: 'BOOTSTRAP_STATE_MISSING', output: 'Unrelated bootstrap diagnostic', ok: false},
  ];
  const rows = render(checks);
  for (const [index, name] of ['Linux container engine', 'Upstream image', 'Upstream toolchain', 'Environment check'].entries()) assert.ok(visibleText(rows[index]).includes(name), name);
  assert.ok(visibleText(rows[1]).includes('No upstream image is recorded.'), 'missing image receipt does not prove an image is absent from Docker');
  assert.ok(!visibleText(rows[0]).includes('dockerDesktopLinuxEngine') && !visibleText(rows[2]).includes('example-image'));
  for (const [index, row] of rows.entries()) {
    const raw = descendants(row).find(node => node.tagName === 'PRE');
    assert.deepEqual(JSON.parse(raw.textContent), checks[index], 'technical evidence remains unchanged');
  }
});
test('technical details remain expanded with keyboard focus across evidence refreshes', () => {
  let [row] = render([packageCheck]);
  let details = descendants(row).find(node => node.tagName === 'DETAILS');
  assert.ok(details, 'each check provides an expandable technical disclosure');
  details.open = true; details.children[0].focus();
  [row] = render([packageCheck]);
  details = descendants(row).find(node => node.tagName === 'DETAILS');
  assert.equal(details.open, true);
  assert.equal(document.activeElement, details.children[0]);
});

const withoutComments = value => value.replace(/\/\*[\s\S]*?\*\//g, '');
const css = withoutComments(fs.readFileSync(path.join(__dirname, '../web_console/static/app.css'), 'utf8'));
const tokenSource = withoutComments(fs.readFileSync(path.join(__dirname, '../web_console/static/tokens.css'), 'utf8'));
const declarations = block => Object.fromEntries([...block.matchAll(/([\w-]+)\s*:\s*([^;]+)/g)].map(([, key, value]) => [key, value.trim()]));
const rules = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].flatMap(([, selectors, block], order) => selectors.split(',').map(selector => ({selector: selector.trim(), declarations: declarations(block), order})));
function colors(theme) {
  const tokens = {};
  for (const [, selector, block] of tokenSource.matchAll(/([^{}]+)\{([^{}]*)\}/g)) if (selector.trim() === ':root') Object.assign(tokens, declarations(block));
  if (theme === 'dark') for (const [, selector, block] of tokenSource.matchAll(/([^{}]+)\{([^{}]*)\}/g)) if (selector.trim() === 'html[data-theme=dark]') Object.assign(tokens, declarations(block));
  const resolve = value => value.replace(/var\((--[\w-]+)\)/g, (_, key) => resolve(tokens[key]));
  return resolve;
}
function resolvedPre(theme, className, rawDetails) {
  const resolve = colors(theme), styles = {color: {value: 'var(--text)', specificity: -1}, background: {value: 'var(--panel)', specificity: -1}};
  for (const rule of rules) {
    const selector = rule.selector;
    const matches = selector === 'pre' || selector === '.raw-details pre' && rawDetails || selector === `.${className}` || selector === `pre.${className}` || selector === `.raw-details .${className}` && rawDetails;
    if (!matches) continue;
    const specificity = (selector.match(/\./g) || []).length * 10 + (/\bpre\b/.test(selector) ? 1 : 0);
    for (const property of ['color', 'background']) if (rule.declarations[property] && specificity >= styles[property].specificity) styles[property] = {value: rule.declarations[property], specificity};
  }
  return Object.fromEntries(Object.entries(styles).map(([key, data]) => [key, resolve(data.value)]));
}
function luminance(hex) {
  const full = hex.length === 4 ? '#' + [...hex.slice(1)].map(c => c + c).join('') : hex;
  const channels = [1, 3, 5].map(at => parseInt(full.slice(at, at + 2), 16) / 255).map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
  return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
}
test('shared status pills never shrink or wrap and long check copy can wrap', () => {
  const pill = rules.find(rule => rule.selector === '.pill').declarations;
  assert.equal(pill['flex-shrink'], '0');
  assert.equal(pill['white-space'], 'nowrap');
  const copy = rules.find(rule => rule.selector === '.validation-row>div').declarations;
  assert.equal(copy['min-width'], '0');
  assert.equal(copy['overflow-wrap'], 'anywhere');
});
test('all dependency evidence panels resolve to readable semantic light and dark colors', () => {
  render([packageCheck]);
  for (const id of ['diagnostics', 'worker', 'events', 'metadata']) {
    const node = descendants(get('dependency-result')).find(item => item.id === `dependency-${id}-output`);
    assert.ok(node && hasClass(node, 'log-output') && hasClass(node.parentNode, 'raw-details'), `${id} uses shared evidence styles`);
  }
  for (const theme of ['light', 'dark']) for (const [className, rawDetails] of [['log-output', true], ['log-output', false], ['compact-pre', false], ['compact-pre', true]]) {
    const resolved = resolvedPre(theme, className, rawDetails);
    const values = [luminance(resolved.color), luminance(resolved.background)].sort((a, b) => b - a);
    const contrast = (values[0] + 0.05) / (values[1] + 0.05);
    assert.ok(contrast >= 4.5, `${theme} ${rawDetails ? 'disclosed ' : ''}${className} contrast ${contrast.toFixed(2)}:1 must be at least 4.5:1`);
    assert.equal(resolved.color, colors(theme)('var(--text)'));
    assert.equal(resolved.background, colors(theme)('var(--panel-soft)'));
    console.log(`Contrast ${theme} ${rawDetails ? 'disclosed ' : ''}${className}: ${contrast.toFixed(2)}:1`);
  }
});
test('only dependency clearing uses the solid danger variant and stays permission gated', () => {
  const html = fs.readFileSync(path.join(__dirname, '../web_console/static/index.html'), 'utf8');
  const button = html.match(/<button\b[^>]*\bid="dependency-clear"[^>]*>/)?.[0];
  assert.ok(button && /class="[^"]*\bdanger-solid\b/.test(button), 'Clear installed dependencies has the solid warning variant');
  assert.ok(/\bdisabled\b/.test(button), 'the initial clear permission gate remains in place');
  const solidActions = [...html.matchAll(/<button\b[^>]*\bid="([^"]+)"[^>]*class="[^"]*\bdanger-solid\b[^>]*>/g)].map(match => match[1]);
  assert.deepEqual(solidActions, ['dependency-clear', 'dependency-clear-confirm'], 'only the dependency clear trigger and its explicit confirmation use solid danger');
  assert.ok(/id="cancel-job"[^>]*class="[^"]*\bdanger\b/.test(html));
});
test('solid danger buttons use semantic colors with white text and AA contrast in both themes', () => {
  const base = rules.find(rule => rule.selector === '.button.danger-solid')?.declarations;
  const hover = rules.find(rule => rule.selector === '.button.danger-solid:hover:not(:disabled)')?.declarations;
  assert.ok(base && hover, 'the public solid danger component defines normal and enabled hover states');
  assert.equal(base.color, 'var(--danger-action-fg)');
  assert.equal(base.background, 'var(--danger-action-bg)');
  assert.equal(hover.background, 'var(--danger-action-hover)');
  for (const theme of ['light', 'dark']) for (const [state, properties] of [['normal', base], ['hover', {...base, ...hover}]]) {
    const resolve = colors(theme), foreground = resolve(properties.color), background = resolve(properties.background);
    assert.ok(['#fff', '#ffffff'].includes(foreground.toLowerCase()), `${theme} danger text is white`);
    const values = [luminance(foreground), luminance(background)].sort((a, b) => b - a);
    const contrast = (values[0] + 0.05) / (values[1] + 0.05);
    assert.ok(contrast >= 4.5, `${theme} ${state} danger contrast ${contrast.toFixed(2)}:1 must be at least 4.5:1`);
    console.log(`Contrast ${theme} ${state} solid danger: ${contrast.toFixed(2)}:1`);
  }
});
test('dependency operations share the profile field width without per-button help hosts', () => {
  const html = fs.readFileSync(path.join(__dirname, '../web_console/static/index.html'), 'utf8');
  for (const action of ['check', 'install', 'clear']) assert.ok(!html.includes(`id="dependency-${action}-help-control"`), 'operation help is consolidated above the buttons');
  for (const id of ['dependency-profile-help-control', 'dependency-states-help-control']) assert.ok(html.includes(`id="${id}"`));
  assert.ok(html.includes('Clear permanently deletes the selected exclusively owned environment.'), 'the destructive consequence stays visible');
  const list = rules.find(rule => rule.selector === '.dependency-actions').declarations;
  const row = rules.find(rule => rule.selector === '.dependency-action-row').declarations;
  const button = rules.find(rule => rule.selector === '.dependency-action-row>.button').declarations;
  assert.equal(list['align-items'], 'stretch');
  assert.equal(row.width, '100%');
  assert.equal(button.width, '100%');
  assert.equal(button['min-width'], '0');
});
test('the shared readiness help explains all actions when the three removed hosts are absent', () => {
  for (const action of ['check', 'install', 'clear']) { const id = `dependency-${action}-help-control`; absentIds.add(id); nodes.delete(id); }
  ui.initializeDefinitions();
  const host = get('dependency-states-help-control');
  assert.ok(host.textContent.includes('Check readiness') && host.textContent.includes('Install managed dependencies') && host.textContent.includes('Clear installed dependencies'));
  assert.ok(host.textContent.includes('COMPLETED: Task finished; check readiness separately.') && host.textContent.includes('exclusively owned'));
  for (const action of ['check', 'install', 'clear']) assert.equal(nodes.has(`dependency-${action}-help-control`), false);
  const tooltip = rules.find(rule => rule.selector === '.tooltip-content').declarations;
  assert.ok(tooltip['max-height']?.includes('var(--space-24px)') && tooltip.overflow === 'auto', 'long combined help remains readable within a small viewport');
});
test('dependency facts use Yes, No and Unverified badges without implying an executed outcome', () => {
  const longPath = 'C:\\Projects\\' + 'long-folder-name\\'.repeat(30) + '.toolchains\\esp';
  render([], {owned: true, can_install: false, can_clear: null, path: longPath, paths: [longPath, 'D:\\SDK'], missing: []});
  const facts = descendants(get('dependency-result')).filter(node => hasClass(node, 'dependency-fact'));
  const fact = label => facts.find(node => node.children[0].textContent === label);
  assert.ok(fact('Exclusive ownership'), 'dependency facts have a dedicated layout');
  for (const [label, expected, style] of [['Exclusive ownership', 'Yes', 'success'], ['Install permitted', 'No', 'subtle'], ['Clear permitted', 'Unverified', 'subtle']]) {
    const badge = fact(label).children[1];
    assert.equal(badge.textContent, expected);
    assert.ok(hasClass(badge, 'pill') && hasClass(badge, style));
    assert.ok(!hasClass(badge, 'error') && !/PASS|FAIL/.test(badge.textContent), 'facts are permissions/ownership rather than execution outcomes');
  }
  assert.equal(fact('Environment path').children[1].textContent, longPath);
  assert.ok(fact('Environment paths').children[1].textContent.includes(longPath) && fact('Environment paths').children[1].textContent.includes('D:\\SDK'));
  assert.ok(hasClass(fact('Environment path'), 'dependency-fact-text'));
  assert.equal(get('dependency-install').disabled, true);
  assert.equal(get('dependency-clear').disabled, true, 'unknown permission never enables a destructive action');
});
test('dependency fact labels and badges align with check rows while long text has room to wrap', () => {
  const row = rules.find(rule => rule.selector === '.dependency-fact')?.declarations;
  assert.ok(row, 'fact layout is scoped to Dependencies');
  assert.equal(row['grid-template-columns'], 'minmax(0,1fr) auto');
  assert.equal(row['align-items'], 'center');
  assert.equal(row.padding, rules.find(rule => rule.selector === '.validation-row').declarations.padding, 'fact badges share check-card right padding');
  const value = rules.find(rule => rule.selector === '.dependency-fact-value').declarations;
  assert.equal(value['min-width'], '0');
  assert.equal(value['overflow-wrap'], 'anywhere');
  assert.equal(value['justify-self'], 'end');
  assert.equal(rules.find(rule => rule.selector === '.dependency-fact-text>.dependency-fact-value').declarations['grid-column'], '1/-1');
  assert.equal(rules.find(rule => rule.selector === '.key-value').declarations['grid-template-columns'], 'minmax(var(--size-90px),.6fr) minmax(0,1fr)', 'device key-value layout remains unchanged');
});
if (failures.length) { console.error(`${failures.length} dependency check regressions failed`); process.exitCode = 1; }
else console.log('Dependency check summaries and evidence contrast regressions passed');
