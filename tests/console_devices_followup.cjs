/* Offline Devices rendering regressions: no service or device access. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const nodes = new Map();
class FakeNode {
  constructor(tag = 'div') { this.tagName = tag.toUpperCase(); this.children = []; this.attributes = {}; this.value = ''; this.hidden = false; this.disabled = false; }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return (this._text || '') + this.children.map(child => child.textContent).join(''); }
  get options() { return this.children.filter(child => child.tagName === 'OPTION'); }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return this.attributes[name] ?? null; }
  addEventListener() {}
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this._text = ''; this.children = [...children]; }
}
const get = id => { if (!nodes.has(id)) nodes.set(id, new FakeNode()); return nodes.get(id); };
const document = {getElementById: get, createElement: tag => new FakeNode(tag), createTextNode: value => { const node = new FakeNode('#text'); node.textContent = value; return node; }};
const window = {};
const source = fs.readFileSync(path.join(__dirname, '../web_console/static/app.js'), 'utf8');
const anchor = '  boot();\n})();';
assert.ok(source.includes(anchor), 'the test disables boot before evaluating the UI');
vm.runInNewContext(source.replace(anchor, `
  window.TestDevices = {state, loadDevices, renderDeviceDetails, renderDevices, setApi(fn) {api = fn;}};
  renderDevices = () => {};
  updateSelection = () => {};
})();`), {document, window, Node: FakeNode, console});
const ui = window.TestDevices;
const failures = [];
async function check(name, action) {
  try { await action(); console.log(`PASS ${name}`); }
  catch (error) { failures.push(name); console.error(`FAIL ${name}: ${error.message}`); }
}
const device = {id: 'physical-xiao', port: 'COM7', name: 'XIAO ESP32-C6', model_validation: 'HARDWARE_TESTED', candidates: [{profile_id: 'xiao', name: 'XIAO ESP32-C6', source: 'public', matched_fields: ['vid', 'pid'], validation: {status: 'UNVERIFIED', scope: []}}]};
async function scan(data) {
  ui.setApi(async url => url === '/api/devices' ? data : {profiles: []});
  await ui.loadDevices();
  return get('device-notice');
}
function inspect(validation) {
  ui.state.devices = [{...device, candidates: [{...device.candidates[0], validation}]}];
  get('device-inspect').value = device.id;
  ui.renderDeviceDetails();
  return get('device-details').textContent;
}
(async () => {
  await check('partial scan keeps a usable XIAO and gives a neutral count', async () => {
    const notice = await scan({status: 'PARTIAL', devices: [device], skipped_count: 1, limitations: ['Passive USB metadata does not prove a commercial board model.', 'Hardware verification has not been performed by this console.']});
    assert.equal(ui.state.devices[0].port, 'COM7');
    assert.equal(notice.textContent, 'Found 1 device. Ignored 1 non-serial interface.');
    assert.equal(notice.getAttribute('role'), 'status');
    assert.equal(notice.className, 'help');
    assert.equal(notice.hidden, false);
  });
  await check('successful scans omit static limitations and clear previous errors', async () => {
    await scan({status: 'DISCOVERY_ERROR', devices: [], limitations: ['Enumeration failed.']});
    const notice = await scan({status: 'OK', devices: [device, {...device, id: 'other', port: 'COM8'}], limitations: ['Static guidance is available beside confirmation.']});
    assert.equal(notice.textContent, 'Found 2 devices.');
    assert.equal(notice.getAttribute('role'), 'status');
    assert.equal(notice.className, 'help');
  });
  await check('an empty successful scan is not a discovery error', async () => {
    const notice = await scan({status: 'OK', devices: [], limitations: ['Passive discovery cannot confirm a model.']});
    assert.equal(notice.textContent, 'No serial devices found.');
    assert.equal(notice.className, 'help');
    assert.equal(notice.getAttribute('role'), 'status');
  });
  await check('actual discovery failures retain the diagnostic as an error', async () => {
    const notice = await scan({status: 'DISCOVERY_ERROR', devices: [], limitations: ['Windows serial enumeration failed.']});
    assert.ok(notice.textContent.includes('Windows serial enumeration failed.'));
    assert.equal(notice.getAttribute('role'), 'alert');
    assert.equal(notice.className, 'field-error');
  });
  await check('a missing discovery driver stays visible as a real failure', async () => {
    const notice = await scan({status: 'DRIVER_UNAVAILABLE', devices: [], limitations: ['pyserial is not installed; passive serial discovery is unavailable.']});
    assert.ok(notice.textContent.includes('pyserial is not installed'));
    assert.equal(notice.getAttribute('role'), 'alert');
    assert.equal(notice.className, 'field-error');
  });
  await check('all invalid interfaces remain a failure with a useful count', async () => {
    const notice = await scan({status: 'DISCOVERY_ERROR', devices: [], skipped_count: 2, limitations: ['Passive USB metadata does not prove a commercial board model.']});
    assert.ok(notice.textContent.includes('Ignored 2 non-serial interfaces.'));
    assert.ok(!notice.textContent.includes('Passive USB metadata'));
    assert.equal(notice.getAttribute('role'), 'alert');
  });
  await check('a physical-board result never upgrades an unverified model rule', () => {
    const detail = inspect({status: 'UNVERIFIED', scope: []});
    assert.ok(detail.includes('Model rule not verified'));
    assert.ok(!detail.includes('HARDWARE TESTED'));
    assert.ok(!detail.includes('Validation scope:'));
    assert.ok(!detail.includes('{"status"') && !detail.includes('"SCOPE"'));
  });
  await check('explicit model validation keeps its declared scope', () => {
    let detail = inspect({status: 'SOFTWARE_TESTED', scope: ['passive enumeration only']});
    assert.ok(detail.includes('Model rule software tested'));
    assert.ok(detail.includes('Validation scope: passive enumeration only'));
    detail = inspect({status: 'HARDWARE_TESTED', scope: ['catalog validation fixture']});
    assert.ok(detail.includes('Model rule hardware tested'));
    assert.ok(detail.includes('Validation scope: catalog validation fixture'));
  });
  await check('legacy and unknown model states have readable labels', () => {
    assert.ok(inspect('UNVERIFIED').includes('Model rule not verified'));
    assert.ok(inspect({status: 'FUTURE_STATE', scope: []}).includes('Model rule verification unavailable'));
  });
  await check('confirmation has a concise title and preserves the model-rule explanation', () => {
    const html = fs.readFileSync(path.join(__dirname, '../web_console/static/index.html'), 'utf8');
    assert.ok(html.includes('<h3>Confirm physical board</h3>'));
    assert.ok(!html.includes('Confirm this physical board'));
    assert.ok(html.includes('A confirmation registers this unit. It does not validate a rule for every board of the same model.'));
  });
  await check('device connection metadata stays grouped directly below the device name', () => {
    ui.state.devices = [{...device, chip: 'ESP32-C6', identity_scope: 'chip'}];
    ui.renderDevices();
    const card = get('device-overview').children[0], heading = card.children[0];
    const identity = heading.children[0];
    assert.equal(identity.children[0].tagName, 'H3');
    assert.equal(identity.children[0].textContent, 'XIAO ESP32-C6');
    assert.ok(identity.children[1].textContent.includes('Port: COM7'));
    assert.ok(identity.children[1].textContent.includes('Chip: ESP32-C6'));
  });
  await check('candidate model cards share a spaced list below their heading', () => {
    ui.state.devices = [{...device, candidates: [device.candidates[0], {...device.candidates[0], profile_id: 'other-model'}]}];
    get('device-inspect').value = device.id; ui.renderDeviceDetails();
    const children = get('device-details').children;
    const index = children.findIndex(node => node.tagName === 'H3' && node.textContent === 'Candidate models');
    assert.equal(children[index].className, 'detail-subheading');
    assert.equal(children[index + 1].className, 'validation-list');
    assert.equal(children[index + 1].children.length, 2);
  });
  if (failures.length) { console.error(`${failures.length} Devices regression(s) failed`); process.exitCode = 1; }
  else console.log('Devices follow-up regressions passed');
})();
