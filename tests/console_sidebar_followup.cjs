/* Offline sidebar preference, accessibility and navigation checks. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web_console/static/app.js'), 'utf8');
const preference = 'riscv-console-sidebar-collapsed';
const pages = {run: 'Run tests', jobs: 'Activity', reports: 'Reports', devices: 'Devices & models', assets: 'Test assets', dependencies: 'Dependencies', database: 'Test database'};

function harness(storage = new Map(), storageFails = false) {
  const nodes = new Map(); let fetches = 0;
  class Node {
    constructor(tag = 'div') {
      this.tagName = tag.toUpperCase(); this.children = []; this.attributes = {}; this.dataset = {}; this.listeners = {}; this.style = {}; this.className = ''; this.value = ''; this.hidden = false; this.checked = false; this.disabled = false;
      this.classList = {
        contains: token => this.className.split(/\s+/).includes(token),
        toggle: (token, force) => { const words = new Set(this.className.split(/\s+/).filter(Boolean)); const add = force === undefined ? !words.has(token) : force; if (add) words.add(token); else words.delete(token); this.className = [...words].join(' '); return add; },
      };
    }
    set id(value) { this._id = value; nodes.set(value, this); } get id() { return this._id; }
    set textContent(value) { this._text = String(value); this.children = []; } get textContent() { return (this._text || '') + this.children.map(child => child.textContent).join(''); }
    setAttribute(key, value) { this.attributes[key] = String(value); }
    getAttribute(key) { return this.attributes[key] ?? null; }
    removeAttribute(key) { delete this.attributes[key]; }
    append(...children) { this.children.push(...children); }
    replaceChildren(...children) { this._text = ''; this.children = []; this.append(...children); }
    addEventListener(type, callback) { (this.listeners[type] ||= []).push(callback); }
    dispatch(type) { for (const callback of this.listeners[type] || []) callback({target: this, currentTarget: this, preventDefault() {}}); }
  }
  const get = id => { if (!nodes.has(id)) { const node = new Node(); node.id = id; } return nodes.get(id); };
  const links = Object.entries(pages).map(([view, title]) => { const link = get(`nav-${view}`); link.className = 'nav-link'; link.dataset.view = view; link.hidden = view === 'database'; const label = get(`nav-label-${view}`); label.dataset.pageTitle = view; label.textContent = title; link.append(label); return link; });
  const views = Object.keys(pages).map(view => { const node = get(`view-${view}`); node.className = 'view'; return node; });
  const document = {
    body: new Node('body'), documentElement: {dataset: {}, clientWidth: 1440, clientHeight: 900},
    getElementById: get, createElement: tag => new Node(tag), createTextNode: value => { const node = new Node('#text'); node.textContent = value; return node; }, addEventListener() {},
    querySelectorAll(selector) {
      if (selector === '.nav-link') return links;
      if (selector === '.view') return views;
      if (selector === '[data-feature]') return [links.find(link => link.dataset.view === 'database')];
      const page = selector.match(/^\[data-page-title="([^"]+)"\]$/); if (page) return [get(`nav-label-${page[1]}`)];
      return [];
    },
  };
  document.body.className = 'existing-page-class'; links.at(-1).dataset.feature = 'database';
  const window = {addEventListener() {}};
  vm.runInNewContext(source.replace('  boot();\n})();', '  window.SidebarUI = {state, boot, showView, applyFeatures, setOnline, renderGroups};\n})();'), {
    document, window, Node, location: {hash: '#jobs'}, console, URLSearchParams,
    localStorage: {getItem(key) {if (storageFails) throw Error('storage unavailable'); return storage.get(key) ?? null;}, setItem(key, value) {if (storageFails) throw Error('storage unavailable'); storage.set(key, String(value));}},
    fetch() {fetches++; return new Promise(() => {});}, setTimeout() {}, clearTimeout() {},
  });
  return {ui: window.SidebarUI, get, links, document, storage, fetches: () => fetches};
}

const groupUI = harness(); groupUI.ui.state.groups = [{id: 'ADD', name: 'ADD', index: 1, case_count: 392}, {id: 'SUB', name: 'SUB', index: 2, case_count: 392}]; groupUI.ui.state.selectedGroups.add('ADD'); groupUI.ui.renderGroups();
const groupRows = groupUI.get('group-list').children;
assert.equal(groupRows[0].children.length, 2, 'a group card keeps its checkbox separate from one wrapping copy container');
assert.equal(groupRows[0].children[1].className, 'group-copy');
assert.deepEqual(groupRows[0].children[1].children.map(node => node.textContent), ['01', 'ADD', '392 Cases'], 'group number precedes the instruction and count on the shared text line');
assert.equal(groupRows[0].children[0].checked, true);
groupRows[1].children[0].checked = true; groupRows[1].children[0].dispatch('change'); assert.equal(groupUI.ui.state.selectedGroups.has('SUB'), true);
groupRows[0].children[0].checked = false; groupRows[0].children[0].dispatch('change'); assert.equal(groupUI.ui.state.selectedGroups.has('ADD'), false);
groupUI.ui.renderGroups(); assert.equal(groupUI.get('group-list').children[1].children[0].checked, true, 'redrawing the cards retains the selected instruction groups');

const storage = new Map([[preference, 'true'], ['riscv-console-theme', 'dark'], ['riscv-console-hidden-jobs:project', '["preserved-job"]']]);
const h = harness(storage);
h.ui.boot();
assert.equal(h.document.body.classList.contains('sidebar-collapsed'), true, 'saved sidebar preference applies synchronously before session loading');
assert.equal(h.fetches(), 1, 'session loading is still pending while the preference is already applied');
const toggle = h.get('sidebar-toggle');
assert.equal(toggle.getAttribute('aria-expanded'), 'false'); assert.equal(toggle.getAttribute('aria-controls'), 'console-sidebar');
assert.equal(toggle.getAttribute('aria-label'), 'Expand sidebar'); assert.equal(toggle.getAttribute('title'), 'Expand sidebar');
for (const link of h.links) { assert.equal(link.getAttribute('aria-label'), pages[link.dataset.view]); assert.equal(link.getAttribute('title'), pages[link.dataset.view], 'collapsed icon links retain native name tooltips'); }
h.ui.applyFeatures({database: false}); h.ui.showView('jobs'); h.ui.state.selectedJob = 'selected-job';
toggle.dispatch('click');
assert.equal(h.document.body.classList.contains('sidebar-collapsed'), false); assert.equal(h.document.body.classList.contains('existing-page-class'), true);
assert.equal(toggle.getAttribute('aria-expanded'), 'true'); assert.equal(toggle.getAttribute('aria-label'), 'Collapse sidebar'); assert.equal(toggle.getAttribute('title'), 'Collapse sidebar');
assert.equal(storage.get(preference), 'false'); assert.equal(storage.get('riscv-console-theme'), 'dark'); assert.equal(storage.get('riscv-console-hidden-jobs:project'), '["preserved-job"]');
toggle.dispatch('click');
assert.equal(h.document.body.classList.contains('sidebar-collapsed'), true); assert.equal(h.ui.state.currentView, 'jobs'); assert.equal(h.ui.state.selectedJob, 'selected-job');
assert.equal(h.links.find(link => link.dataset.view === 'jobs').getAttribute('aria-current'), 'page'); assert.equal(h.links.at(-1).hidden, true, 'collapsing cannot reveal the disabled database feature');
assert.equal(h.fetches(), 1, 'the sidebar toggle never submits work or refreshes services');
h.ui.setOnline(true); assert.equal(h.get('connection-dot').getAttribute('aria-label'), 'Service connected');
h.ui.setOnline(false); assert.equal(h.get('connection-dot').getAttribute('title'), 'Reconnecting…');
const restored = harness(storage); restored.ui.boot(); assert.equal(restored.document.body.classList.contains('sidebar-collapsed'), true);
const expanded = harness(new Map([[preference, 'false']])); expanded.ui.boot(); assert.equal(expanded.document.body.classList.contains('sidebar-collapsed'), false);
const fallback = harness(new Map(), true); fallback.ui.boot(); assert.equal(fallback.document.body.classList.contains('sidebar-collapsed'), false); fallback.get('sidebar-toggle').dispatch('click'); assert.equal(fallback.document.body.classList.contains('sidebar-collapsed'), true, 'blocked storage does not disable the current-page toggle');
const html = fs.readFileSync(path.join(__dirname, '../web_console/static/index.html'), 'utf8');
assert.match(html, /<aside[^>]*id="console-sidebar"/);
assert.match(html, /class="sidebar-header"/);
assert.match(html, /<button[^>]*id="sidebar-toggle"[^>]*aria-controls="console-sidebar"/);
assert.match(html, /class="sidebar-toggle-icon"[^>]*aria-hidden="true"/);
for (const [, content] of html.matchAll(/<a[^>]*data-view="[^"]+"[^>]*>([\s\S]*?)<\/a>/g)) assert.match(content, /class="nav-label"/);
assert.match(html, /id="theme-toggle"[^>]*aria-label="Switch appearance"[^>]*title="Switch appearance"/);
assert.match(html, /class="theme-icon" aria-hidden="true"/); assert.match(html, /class="theme-label">Switch appearance/);
console.log('Sidebar collapse, persisted preference and accessible navigation regressions passed');
