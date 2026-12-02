import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from timing_html import write_timing_html


_DATA = re.compile(r'<script type="application/json" id="report-data">(.*?)</script>', re.DOTALL)
_INJECTION = "</script><script>globalThis.compromised = true</script>"


def example_row(index=133):
    return {
        "board": "xiao", "operation": "ADD", "index": index, "case_id": f"example-{index}",
        "source_line": 1337, "rd": 6, "rs1": 7, "rs2": 8, "immediate": None,
        "a": "0x00000001", "b": "0x00000001", "expected": "0x00000002", "actual": "0x00000002",
        "status": "PASS", "timing_samples": 10000, "timing_mean_cycles": 2.62,
        "timing_stdev_cycles": 6.2, "timing_min_cycles": 2, "timing_max_cycles": 64,
        "timing_mean_ns": 16.375, "timing_stdev_ns": 38.75, "timing_changed_results": 0,
        "timing_sum_cycles": 26200, "timing_sum_sq_cycles": 9007199254740993,
    }


def example_summary():
    return {
        "status": "PASS", "synthetic": True, "timing": {"repeats": 10000, "host_elapsed_seconds": 31.2},
        "argv": ["PRIVATE_FIXTURE_VALUE"],
        "manifest": {"groups": [{"operation": "ADD", "file": "I-add-00.S"}]},
        "boards": [{
            "board": "xiao", "timing_cpu_hz": 160000000, "status": "PASS",
            "timing_host_seconds": {"total": 6.0}, "timing_single_suite_seconds": 0.004,
            "groups": [{"operation": "ADD", "status": "PASS", "passed": 15, "received": 15,
                        "total": 15, "timing": {"mean_cycles": 7526.64, "stdev_cycles": 22089.56}}],
        }],
    }


class TimingHTMLTests(unittest.TestCase):
    def test_report_embeds_both_formats_safely(self):
        first = example_row()
        first["test_description"] = _INJECTION
        first["timing"] = {"first_cycles": 64, "first_ns": 400, "subsequent": {"samples": 9999}}
        old = dict(example_row(1), timing_samples=100)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.html"
            write_timing_html(path, example_summary(), [first, old])
            html = path.read_text(encoding="utf-8")
        payload = json.loads(_DATA.search(html).group(1))
        self.assertEqual(payload["summary"]["timing"]["repeats"], 10000)
        self.assertEqual(payload["cases"][0]["test_description"], _INJECTION)
        self.assertEqual(payload["cases"][0]["timing_first_cycles"], 64)
        self.assertEqual(payload["cases"][0]["timing_subsequent"]["samples"], 9999)
        self.assertEqual(payload["cases"][0]["timing_sum_sq_cycles"], "9007199254740993")
        self.assertEqual(payload["cases"][1]["timing_samples"], 100)
        self.assertNotIn("timing_first_cycles", payload["cases"][1])
        self.assertNotIn(_INJECTION, html)
        self.assertNotIn("PRIVATE_FIXTURE_VALUE", html)
        self.assertNotIn('<script src=', html)
        self.assertNotIn('<th scope="col">First-pass suite estimate', html)
        self.assertIn('Unique cases (matched / received / planned)', html)
        self.assertIn('<details id="group-details">', html)
        self.assertIn('<form method="dialog"><button type="submit" autofocus>Close', html)

    @unittest.skipUnless(shutil.which("node"), "Node.js is optional for the interactive HTML smoke test")
    def test_case_list_and_detail_interactions(self):
        rows = [example_row(index) for index in range(15)]
        rows[0].update(index=133, case_id="add-one-to-one", timing_first_cycles=64, timing_first_ns=400,
                       timing_subsequent={"samples": 9999, "mean_cycles": 2, "mean_ns": 12.5,
                                          "stdev_cycles": 0, "stdev_ns": 0})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.html"
            write_timing_html(path, example_summary(), rows)
            subprocess.run([shutil.which("node"), "-e", _JS_SMOKE, str(path)], check=True, timeout=15)


# A minimal DOM double for exercising the embedded script without a browser or network.
_JS_SMOKE = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
class Element {
  constructor() {
    this.children = [];
    this.handlers = {};
    this.text = "";
    this.value = "";
  }
  set textContent(value) { this.text = String(value); this.children = []; }
  get textContent() { return [this.text, ...this.children.map((child) => child.textContent)].join(" "); }
  append(...children) { this.children.push(...children); }
  replaceChildren() { this.children = []; }
  hasChildNodes() { return this.children.length > 0; }
  setAttribute() {}
  addEventListener(name, callback) { this.handlers[name] = callback; }
  dispatch(name) { this.handlers[name](); }
  focus() {}
  showModal() { this.open = true; }
  close() { this.open = false; }
}
const html = fs.readFileSync(process.argv[1], "utf8");
const scripts = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)];
const elements = new Map([...html.matchAll(/id="([^"]+)"/g)].map((match) => [match[1], new Element()]));
const el = (id) => elements.get(id);
el("report-data").textContent = scripts[0][1];
vm.runInNewContext(scripts[1][1], {document: {getElementById: el, createElement: () => new Element()}});
assert.equal(el("case-rows").children.length, 12);
assert.match(el("page-status").textContent, /1–12 of 15/);
assert.match(el("run-repeats").textContent, /Each group runs 10,000 times/);
assert.match(el("run-repeats").textContent, /same case on the same board/);
assert.doesNotMatch(el("group-rows").textContent, /7,526\.64|22,089\.56/);
assert.doesNotMatch(el("board-rows").textContent, /4,000 µs/);
el("board-rows").children[0].children[0].children[0].dispatch("click");
assert.match(el("detail-body").textContent, /First-pass suite estimate.*4,000 µs/);
el("detail").close();
const detailButton = () => el("case-rows").children[0].children.at(-1).children[0];
assert.match(detailButton().textContent, /Detail/);
assert.match(el("case-rows").children[0].textContent, /16\.375.*38\.75/);
detailButton().dispatch("click");
assert.equal(el("detail").open, true);
assert.match(el("detail-body").textContent, /I-add-00\.S:1337/);
assert.match(el("detail-body").textContent, /2\.62 cycles \/ 16\.375 ns/);
assert.match(el("detail-body").textContent, /Exact counter totals.*9007199254740993/);
assert.match(el("detail-body").textContent, /64 cycles \/ 400 ns/);
assert.match(el("detail-body").textContent, /9,999/);
assert.match(el("detail-body").textContent, /2 cycles \/ 12\.5 ns/);
el("next-page").dispatch("click");
assert.match(el("page-status").textContent, /13–15 of 15/);
el("case-filter").value = "#133 16.375 modulo";
el("case-filter").dispatch("input");
assert.match(el("page-status").textContent, /1 matching cases/);
el("case-filter").value = "example-1 ";
el("case-filter").dispatch("input");
detailButton().dispatch("click");
assert.match(el("detail-body").textContent, /First and subsequent samples are unavailable/);
"""
