/* Exercise the real UI functions without requiring a connected browser. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const nodes = new Map();
class FakeNode {
  constructor() { this.children = []; this.textContent = ""; this.value = ""; this.hidden = false; this.disabled = false; }
  set id(value) { this._id = value; nodes.set(value, this); }
  get id() { return this._id; }
  setAttribute(key, value) { this[key] = value; }
  addEventListener() {}
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  scrollIntoView() { this.scrolled = (this.scrolled || 0) + 1; }
}
const document = {
  getElementById(id) { if (!nodes.has(id)) { const node = new FakeNode(); node.id = id; } return nodes.get(id); },
  createElement() { return new FakeNode(); },
  createTextNode(text) { const node = new FakeNode(); node.textContent = text; return node; },
};
const window = {};
const source = fs.readFileSync(path.join(__dirname, "../web_console/static/app.js"), "utf8");
const anchor = "  boot();\n})();";
assert.ok(source.includes(anchor), "UI test instrumentation anchor exists");
const instrumented = source.replace(anchor, `
  window.ConsoleTest = {state, loadJobDetail, openReport, loadReports,
    setApi(fn) { api = fn; }, setReportRenderer(fn) { renderReport = fn; },
    setLibraryRenderer(fn) { renderReportLibrary = fn; }};
})();`);
vm.runInNewContext(instrumented, {window, document, Node: FakeNode, URLSearchParams, console});
const ui = window.ConsoleTest;

(async () => {
  ui.setApi(async (url) => {
    if (url.includes("/events")) return {events: []};
    const id = url.includes("/A?") ? "A" : "B";
    return {id, title: `Job ${id}`, status: id === "A" ? "RUNNING" : "PASS"};
  });
  for (const [id, hidden] of [["A", false], ["B", true], ["A", false]]) {
    ui.state.selectedJob = id;
    await ui.loadJobDetail();
    assert.equal(document.getElementById("job-detail-title").textContent, `Job ${id}`);
    assert.equal(document.getElementById("cancel-job").hidden, hidden);
  }

  const pending = new Map(), rendered = [];
  ui.setApi((url) => new Promise((resolve) => pending.set(new URLSearchParams(url.split("?")[1]).get("report_id"), resolve)));
  ui.setReportRenderer((_report, id) => { rendered.push(id); ui.state.reportId = id; });
  ui.setLibraryRenderer(() => {});
  const first = ui.openReport("A"), second = ui.openReport("B");
  pending.get("B")({run_id: "B"}); await second;
  pending.get("A")({run_id: "A"}); await first;
  assert.deepEqual(rendered, ["B"]);
  assert.equal(ui.state.reportId, "B");
  assert.equal(document.getElementById("report-detail-card").scrolled, 1);

  const all = Array.from({length: 203}, (_, index) => ({run_id: `run-${index}`}));
  ui.state.reports = [];
  ui.setApi(async (url) => {
    const params = new URLSearchParams(url.split("?")[1]);
    const offset = Number(params.get("offset")), limit = Number(params.get("limit"));
    return {reports: all.slice(offset, offset + limit), has_more: offset + limit < all.length};
  });
  await ui.loadReports(); assert.equal(ui.state.reports.length, 200); assert.equal(ui.state.reportsHaveMore, true);
  await ui.loadReports(true); assert.equal(ui.state.reports.length, 203); assert.equal(ui.state.reportsHaveMore, false);
  await ui.loadReports(); assert.equal(ui.state.reports.length, 203, "refresh retains access to already loaded older pages");
  console.log("UI cache, response ordering and history pagination regressions passed");
})().catch((error) => { console.error(error); process.exitCode = 1; });
