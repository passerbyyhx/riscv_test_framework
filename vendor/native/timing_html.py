"""Create an offline, interactive view of ACT4-derived run results."""

from __future__ import annotations

import json
from pathlib import Path


def _fields(mapping, names):
    return {name: mapping[name] for name in names.split() if name in mapping}


def _case_data(row):
    data = _fields(
        row,
        "board operation index case_id source_line source_file source_path rd rs1 rs2 immediate description test_description "
        "a b expected actual status timing_samples timing_mean_cycles timing_stdev_cycles "
        "timing_min_cycles timing_max_cycles timing_mean_ns timing_stdev_ns timing_min_ns timing_max_ns "
        "timing_changed_results timing_first_cycles timing_first_ns timing_subsequent",
    )
    timing = row.get("timing") or {}
    for key in ("first_cycles", "first_ns", "subsequent"):
        if key in timing:
            data.setdefault(f"timing_{key}", timing[key])
    for key in ("timing_sum_cycles", "timing_sum_sq_cycles"):
        value = row.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            # JavaScript numbers cannot represent every 64-bit counter total.
            data[key] = str(value)
    return data


def write_timing_html(path, summary, case_rows):
    """Write a self-contained report with data from one run."""
    path = Path(path)
    overview = _fields(
        summary,
        "run_id started_utc runner_version status timing manifest host_elapsed_seconds "
        "host_phases_seconds repeats error synthetic",
    )
    overview["boards"] = [
        {
            **_fields(board, "board status requested_port active_port timing_cpu_hz timing_single_suite_seconds "
                             "timing_host_seconds timing_host_phases_seconds error"),
            "groups": board.get("groups", []),
        }
        for board in summary.get("boards", [])
    ]
    data = json.dumps(
        {"summary": overview, "cases": [_case_data(row) for row in case_rows]},
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    )
    # The HTML parser recognizes script end tags even in a JSON data block.
    data = data.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(_PAGE_START + data + _PAGE_END, encoding="utf-8")
    temporary.replace(path)


_PAGE_START = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ACT4-derived ESP32-C6 timing report</title>
<style>
:root {
  color-scheme: light dark;
  --bg: #eef3f8; --surface: #fff; --ink: #16263a; --muted: #4b5d72;
  --border: #d5dfe9; --accent: #1255a3; --highlight: #e9f3ff;
  --pass: #126247; --alert: #9c3522;
  font: 1rem/1.42 system-ui, sans-serif;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #111923; --surface: #192536; --ink: #e7eef8; --muted: #aec0d4;
    --border: #3a4d66; --accent: #a5cfff; --highlight: #223956;
    --pass: #9ae9c7; --alert: #ffb8a8;
  }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); }
main { max-width: 76rem; margin: auto; padding: clamp(.8rem, 2.5vw, 1.7rem); }
h1, h2, h3, p { margin-top: 0; }
h1 { line-height: 1.15; font-size: clamp(1.65rem, 4vw, 2.45rem); margin-bottom: .4rem; }
h2 { font-size: 1.25rem; margin-bottom: .6rem; }
h3 { font-size: 1rem; margin: .9rem 0 .3rem; }
p { margin-bottom: .7rem; }
.eyebrow { text-transform: uppercase; letter-spacing: .09em; color: var(--accent); font-size: .8rem; font-weight: 700; }
.subtle { color: var(--muted); }
.warning { color: var(--alert); font-weight: 600; overflow-wrap: anywhere; }
.demo { color: var(--alert); border: 2px solid currentColor; background: var(--surface); border-radius: .4rem; padding: .55rem .75rem; font-weight: 750; }
.passed { color: var(--pass); font-weight: 650; }
.panel { background: var(--surface); border: 1px solid var(--border); border-radius: .65rem; padding: clamp(.65rem, 1.5vw, 1rem); margin: .7rem 0; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 11rem), 1fr)); gap: .6rem; margin: .5rem 0; }
.card { padding: .35rem .6rem; background: var(--bg); border-radius: .45rem; min-width: 0; }
.card dt { color: var(--muted); font-size: .85rem; }
.card dd { margin: 0; font-size: 1.13rem; font-weight: 650; overflow-wrap: anywhere; }
.filters { display: flex; gap: .65rem 1rem; flex-wrap: wrap; margin: .75rem 0; }
.filters label { display: grid; font-weight: 650; gap: .2rem; min-width: 9rem; }
.filters label:last-child { flex: 1; min-width: min(100%, 17rem); }
button, input, select {
  font: inherit; color: var(--ink); background: var(--surface); border: 1px solid var(--border);
  border-radius: .35rem; padding: .3rem .55rem;
}
button { cursor: pointer; }
button:disabled { cursor: default; color: var(--muted); opacity: .65; }
button.link { color: var(--accent); background: transparent; border: 0; text-align: left; padding: 0; text-decoration: underline; text-underline-offset: .16em; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; }
.scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; white-space: nowrap; font-variant-numeric: tabular-nums; }
th, td { border-bottom: 1px solid var(--border); text-align: left; padding: .45rem .58rem; }
th { background: var(--bg); font-size: .86rem; }
tbody tr:hover, tbody tr:focus-within { background: var(--highlight); }
.pager { display: flex; align-items: center; gap: .6rem; flex-wrap: wrap; padding-top: .65rem; }
.pager p { margin: 0 auto 0 0; }
code { font-family: ui-monospace, "Cascadia Mono", Consolas, monospace; overflow-wrap: anywhere; }
.facts { display: grid; grid-template-columns: minmax(8rem, auto) minmax(0, 1fr); gap: .2rem .8rem; }
.facts dt { color: var(--muted); }
.facts dd { margin: 0; overflow-wrap: anywhere; }
details summary { cursor: pointer; color: var(--accent); }
dialog { color: var(--ink); background: var(--surface); border: 1px solid var(--border); border-radius: .8rem; width: min(42rem, calc(100% - 2rem)); max-height: calc(100% - 2rem); padding: 1.1rem; }
dialog::backdrop { background: #0b1629a6; }
dialog form { float: right; margin-left: .7rem; }
dialog .facts { margin-bottom: 1rem; }
@media (max-width: 34rem) {
  .facts { grid-template-columns: minmax(0, 1fr); gap: 0; }
  .facts dd { margin-bottom: .35rem; }
}
</style>
</head>
<body>
<main>
<header>
<p class="eyebrow">ESP32-C6 / RV32I</p>
<h1>ACT4-derived timing report</h1>
<p class="demo" id="synthetic-demo" hidden>SYNTHETIC DEMO / NO BOARD MEASUREMENTS</p>
<p class="subtle" id="run-identity"></p>
</header>
<noscript><p class="warning">Enable JavaScript to view the interactive tables. All report data is included in this file.</p></noscript>
<section class="panel" aria-labelledby="run-title">
<h2 id="run-title">Run overview</h2>
<dl class="cards" id="run-cards"></dl>
<p id="run-warning" class="warning" hidden></p>
<p id="run-repeats" class="subtle"></p>
<details><summary>Measurement scope and host timing</summary>
<p id="run-scope" class="subtle"></p><dl class="facts" id="phase-values"></dl>
</details>
</section>
<section class="panel" aria-labelledby="board-title">
<h2 id="board-title">Boards</h2>
<div class="scroll" tabindex="0" role="region" aria-label="Board results">
<table aria-labelledby="board-title">
<thead><tr><th scope="col">Board</th><th scope="col">Status</th><th scope="col">Unique cases (matched / received / planned)</th><th scope="col">CPU clock</th><th scope="col">Host wall time</th></tr></thead>
<tbody id="board-rows"></tbody>
</table>
</div>
</section>
<section class="panel" aria-labelledby="case-title">
<h2 id="case-title">Instruction cases</h2>
<div class="filters">
<label for="board-filter">Board<select id="board-filter"><option value="">All boards</option></select></label>
<label for="operation-filter">Instruction<select id="operation-filter"><option value="">All instructions</option></select></label>
<label for="case-filter">Find a case<input id="case-filter" type="search" placeholder="Case label, index, operand, or timing"></label>
</div>
<details id="group-details">
<summary>Browse instruction groups</summary>
<div class="scroll" tabindex="0" role="region" aria-label="Group results">
<table aria-label="Group results">
<thead><tr><th scope="col">Board</th><th scope="col">Instruction</th><th scope="col">Status</th><th scope="col">Unique cases (matched / received / planned)</th></tr></thead>
<tbody id="group-rows"></tbody>
</table>
</div>
</details>
<div class="scroll" tabindex="0" role="region" aria-label="Case results">
<table aria-label="Case results">
<thead><tr><th scope="col">Board / instruction</th><th scope="col">Case</th><th scope="col">Status</th><th scope="col">N</th><th scope="col">Mean (ns)</th><th scope="col">Sample SD (ns)</th><th scope="col">Details</th></tr></thead>
<tbody id="case-rows"></tbody>
</table>
</div>
<div class="pager">
<p id="page-status" class="subtle" aria-live="polite"></p>
<button id="previous-page" type="button">Previous</button>
<button id="next-page" type="button">Next</button>
</div>
</section>
</main>
<dialog id="detail" aria-labelledby="detail-title">
<form method="dialog"><button type="submit" autofocus>Close</button></form>
<h2 id="detail-title"></h2>
<div id="detail-body"></div>
</dialog>
<script type="application/json" id="report-data">"""

_PAGE_END = r"""</script>
<script>
"use strict";
const {summary, cases} = JSON.parse(document.getElementById("report-data").textContent);
const el = (id) => document.getElementById(id);
const boards = summary.boards ?? [];
const timing = summary.timing ?? {};
const source = summary.manifest ?? {};
const fileByOperation = new Map((source.groups ?? []).map((g) => [g.operation, g.file]));
const boardByLabel = new Map(boards.map((b) => [b.board, b]));
const groupRows = boards.flatMap((b) => (b.groups ?? []).map((g) => ({board: b.board, group: g})));
const pageSize = 12;
const none = "—";
const number = new Intl.NumberFormat("en-US", {maximumFractionDigits: 3});
const present = (value) => value !== undefined && value !== null && value !== "";
const finite = (value) => present(value) && Number.isFinite(Number(value));
const num = (value) => finite(value) ? number.format(Number(value)) : none;
const seconds = (value) => finite(value) ? num(value) + " s" : none;
const shortDuration = (value) => finite(value) ? num(Number(value) * 1e6) + " µs" : none;
const clock = (value) => finite(value) && Number(value) > 0 ? num(Number(value) / 1000000) + " MHz" : none;
const label = (value) => present(value) ? String(value) : none;
const register = (value) => !present(value) ? none : /^x/i.test(String(value)) ? String(value) : "x" + value;
const ratio = (g) => [g.passed, g.received, g.total].map(num).join(" / ");
const descriptions = {
  ADD: "Adds both operands modulo 2³².",
  SUB: "Subtracts the second operand from the first modulo 2³².",
  AND: "Keeps each bit set only when both operand bits are set.",
  OR: "Keeps each bit set when either operand bit is set.",
  XOR: "Keeps each bit set when the operand bits differ.",
  SLL: "Shifts the first operand left by the low five bits of the second and fills with zeros.",
  SRL: "Shifts the first operand right by the low five bits of the second and fills with zeros.",
  SRA: "Shifts the first operand right by the low five bits of the second and copies the sign bit.",
  SLT: "Writes 1 when the first signed 32-bit operand is less than the second, otherwise 0.",
  SLTU: "Writes 1 when the first unsigned 32-bit operand is less than the second, otherwise 0.",
  ADDI: "Adds a sign-extended 12-bit immediate modulo 2³².",
  ANDI: "Computes bitwise AND with a sign-extended 12-bit immediate.",
  ORI: "Computes bitwise OR with a sign-extended 12-bit immediate.",
  XORI: "Computes bitwise XOR with a sign-extended 12-bit immediate.",
  SLLI: "Shifts the first operand left by the 5-bit shift immediate and fills with zeros.",
  SRLI: "Shifts the first operand right by the 5-bit shift immediate and fills with zeros.",
  SRAI: "Shifts the first operand right by the 5-bit shift immediate and copies the sign bit.",
  SLTI: "Writes 1 when the signed first operand is less than the sign-extended immediate, otherwise 0.",
  SLTIU: "Sign-extends the immediate, then compares both operands as unsigned 32-bit values and writes 1 if the first is less, otherwise 0.",
};
function node(tag, value, className) {
  const result = document.createElement(tag);
  if (present(value)) result.textContent = String(value);
  if (className) result.className = className;
  return result;
}
function warning(destination, message) {
  if (present(message)) destination.append(node("p", message, "warning"));
}
function definition(list, term, value) {
  list.append(node("dt", term), node("dd", label(value)));
}
function card(term, value) {
  const item = node("div", null, "card");
  definition(item, term, value);
  el("run-cards").append(item);
}
function statusCell(status) {
  return node("td", label(status), status === "PASS" ? "passed" : /FAIL|ERROR|UNVERIFIED/.test(status ?? "") ? "warning" : "");
}
function showPhaseValues(list, phases) {
  if (!phases || typeof phases !== "object") return;
  for (const [name, value] of Object.entries(phases)) {
    if (finite(value)) definition(list, name.replaceAll("_", " "), seconds(value));
  }
}
function button(value, title) {
  const result = node("button", value, "link");
  result.type = "button";
  if (title) result.setAttribute("aria-label", title);
  return result;
}
function addDataCells(row, values) {
  for (const value of values) row.append(node("td", value));
}
function blankRow(body, columns, message) {
  const row = node("tr");
  const cell = node("td", message, "subtle");
  cell.colSpan = columns;
  row.append(cell);
  body.append(row);
}
function sourceFile(row) {
  return row.source_file ?? row.source_path ?? fileByOperation.get(row.operation);
}
function hostSeconds(board) {
  const value = board.timing_host_seconds;
  return value && typeof value === "object" ? value.total ?? value.elapsed : value;
}
function toNs(cycles, cpuHz) {
  return finite(cycles) && finite(cpuHz) && Number(cpuHz) > 0 ? Number(cycles) * 1e9 / Number(cpuHz) : null;
}
function timingValue(cycles, nano, cpuHz) {
  const ns = nano ?? toNs(cycles, cpuHz);
  return [finite(cycles) ? num(cycles) + " cycles" : "",
    finite(ns) ? num(ns) + " ns" : ""]
    .filter(Boolean).join(" / ") || none;
}
function addStats(body, statistics, cpuHz, showRange = true) {
  const list = node("dl", null, "facts");
  const samples = statistics.samples;
  const enough = finite(samples) && Number(samples) >= 2;
  definition(list, "Samples", num(samples));
  definition(list, "Mean", timingValue(statistics.mean_cycles, statistics.mean_ns, cpuHz));
  definition(list, "Sample standard deviation", enough
    ? timingValue(statistics.stdev_cycles, statistics.stdev_ns, cpuHz) : none);
  if (showRange) {
    definition(list, "Minimum", timingValue(statistics.min_cycles, statistics.min_ns, cpuHz));
    definition(list, "Maximum", timingValue(statistics.max_cycles, statistics.max_ns, cpuHz));
  }
  body.append(list);
  if (!finite(samples) || Number(samples) === 0) {
    body.append(node("p", "No timing samples are available for this record.", "subtle"));
  } else if (!enough) {
    body.append(node("p", "Sample standard deviation requires two or more observations.", "subtle"));
  }
}
function openDetail(title) {
  const dialog = el("detail");
  el("detail-title").textContent = title;
  const body = el("detail-body");
  body.replaceChildren();
  dialog.showModal();
  return body;
}
function selectGroup(board, operation) {
  el("board-filter").value = board;
  el("operation-filter").value = operation;
  el("case-filter").value = "";
  el("group-details").open = false;
  filter();
  el("case-filter").focus();
}
function showCase(row) {
  const body = openDetail(row.board + " · " + row.operation + " · " + (row.case_id ?? "#" + row.index));
  body.append(node("p", row.test_description ?? row.description ?? descriptions[row.operation]));
  const list = node("dl", null, "facts");
  const rhs = present(row.immediate) ? label(row.immediate) : register(row.rs2);
  definition(list, "Instruction form", row.operation.toLowerCase() + " " + [register(row.rd), register(row.rs1), rhs].join(", "));
  definition(list, "Result status", row.status);
  definition(list, "Case index (zero-based)", num(row.index));
  definition(list, "First effective operand", label(row.a) + " (" + register(row.rs1) + ")");
  definition(list, "Second effective operand", label(row.b) + (present(row.immediate) ? " (immediate " + row.immediate + ")" : " (" + register(row.rs2) + ")"));
  if (/^(SLL|SRL|SRA)I?$/.test(row.operation) && finite(row.b)) {
    definition(list, "Effective shift amount", (Number(row.b) & 31) + " bits");
  }
  definition(list, "Destination", register(row.rd));
  definition(list, "Expected result", row.expected);
  definition(list, "Actual result", row.actual);
  const file = sourceFile(row);
  definition(list, "Upstream source", present(file) && present(row.source_line) ? file + ":" + row.source_line : file ?? row.source_line);
  if (present(row.timing_changed_results)) definition(list, "Changed results during repeats", row.timing_changed_results);
  body.append(list);
  if (register(row.rd) === "x0") {
    body.append(node("p", "Writes to x0 are discarded. Its architectural value stays zero.", "subtle"));
  } else if (present(row.rd) && (register(row.rd) === register(row.rs1) || register(row.rd) === register(row.rs2))) {
    body.append(node("p", "The destination also serves as an input register. The instruction uses the old input before writing the result.", "subtle"));
  }
  if (row.status === "UNVERIFIED") warning(body, "The run retained an instruction result without a complete timing record.");
  const cpuHz = boardByLabel.get(row.board)?.timing_cpu_hz;
  body.append(node("h3", "Timing for this case"));
  body.append(node("p", "These statistics use every retained sample of this case on this board, including the first sample.", "subtle"));
  addStats(body, {
    samples: row.timing_samples, mean_cycles: row.timing_mean_cycles, stdev_cycles: row.timing_stdev_cycles,
    min_cycles: row.timing_min_cycles, max_cycles: row.timing_max_cycles, mean_ns: row.timing_mean_ns,
    stdev_ns: row.timing_stdev_ns, min_ns: row.timing_min_ns, max_ns: row.timing_max_ns,
  }, cpuHz);
  if (present(row.timing_sum_cycles) || present(row.timing_sum_sq_cycles)) {
    const totals = node("details");
    const values = node("dl", null, "facts");
    definition(values, "Sum of cycle counts", row.timing_sum_cycles);
    definition(values, "Sum of squared cycle counts", row.timing_sum_sq_cycles);
    totals.append(node("summary", "Exact counter totals for this case"), values);
    body.append(totals);
  }
  const first = timingValue(row.timing_first_cycles, row.timing_first_ns, cpuHz);
  body.append(node("h3", "First-sample diagnostics"));
  if (first === none) {
    body.append(node("p", "First and subsequent samples are unavailable for this record.", "subtle"));
    return;
  }
  const diagnostic = node("dl", null, "facts");
  definition(diagnostic, "First sample", first);
  body.append(diagnostic);
  if (row.timing_subsequent?.samples > 0) {
    body.append(node("p", "Subsequent samples exclude the first sample.", "subtle"));
    addStats(body, row.timing_subsequent, cpuHz, false);
  } else {
    const message = Number(row.timing_samples) === 1
      ? "This case has one sample." : "Subsequent-sample statistics are unavailable for this record.";
    body.append(node("p", message, "subtle"));
  }
}
function showOverview() {
  el("synthetic-demo").hidden = !summary.synthetic;
  el("run-identity").textContent = [summary.run_id, summary.started_utc, summary.runner_version && "Runner " + summary.runner_version].filter(present).join(" · ");
  const complete = ["PASS", "FAIL", "FAIL_OR_ERROR", "ERROR"].includes(summary.status);
  card("Run status", summary.status);
  const repeats = timing.repeats ?? summary.repeats;
  card(complete ? "Run host wall time" : "Host wall time so far", seconds(timing.host_elapsed_seconds ?? summary.host_elapsed_seconds));
  card("Passes per group", num(repeats));
  card("Retained case rows", num(cases.length));
  const repeated = finite(repeats) && Number(repeats) > 0
    ? "Each group runs " + num(repeats) + " times, giving each complete case " + num(repeats) + " timing samples. " : "";
  el("run-repeats").textContent = repeated + "Mean and sample SD compare repeated timings of the same case on the same board.";
  const scope = source.scope ?? "Selected ACT4-derived RV32I integer cases.";
  const measurement = timing.measurement_scope ?? "Case samples use the ESP32-C6 HP core cycle-counter delta around the native instruction and include counter-read and instruction-fetch effects. Nanoseconds use the reported CPU clock.";
  el("run-scope").textContent = [scope, measurement, "Host wall time is separate.", source.source_commit && "ACT4 source revision " + source.source_commit + "."].filter(present).join(" ");
  const caution = [summary.error, !complete && "Run in progress. Group and case counts may still change."].filter(Boolean).join(" ");
  el("run-warning").hidden = !caution;
  el("run-warning").textContent = caution;
  const phases = el("phase-values");
  showPhaseValues(phases, timing.host_phases_seconds ?? summary.host_phases_seconds);
  const table = el("board-rows");
  for (const b of boards) {
    const row = node("tr");
    const cell = node("td");
    const link = button(b.board, "Show board details for " + b.board);
    link.addEventListener("click", () => {
      const body = openDetail("Board · " + b.board);
      const list = node("dl", null, "facts");
      definition(list, "Status", b.status);
      definition(list, "Requested port", b.requested_port);
      definition(list, "Active port", b.active_port);
      definition(list, "CPU clock", clock(b.timing_cpu_hz));
      definition(list, "Host wall time", seconds(hostSeconds(b)));
      showPhaseValues(list, b.timing_host_phases_seconds ?? b.timing_host_seconds);
      body.append(list);
      if (finite(b.timing_single_suite_seconds)) {
        const diagnostic = node("details");
        const values = node("dl", null, "facts");
        definition(values, "First-pass suite estimate", shortDuration(b.timing_single_suite_seconds));
        diagnostic.append(node("summary", "Native harness diagnostic"), values,
          node("p", "This estimate sums the first full harness pass of each group.", "subtle"));
        body.append(diagnostic);
      }
      warning(body, b.error);
    });
    cell.append(link);
    row.append(cell, statusCell(b.status));
    const totals = {passed: 0, received: 0, total: 0};
    for (const group of b.groups ?? []) {
      for (const key of Object.keys(totals)) totals[key] += Number(group[key] ?? 0);
    }
    addDataCells(row, [ratio(totals), clock(b.timing_cpu_hz), seconds(hostSeconds(b))]);
    table.append(row);
  }
  if (!boards.length) blankRow(table, 5, "No board results are available.");
}
function searchText(row) {
  const cpuHz = boardByLabel.get(row.board)?.timing_cpu_hz;
  const measurements = [
    row.timing_samples, row.timing_changed_results,
    row.timing_mean_cycles, row.timing_mean_ns ?? toNs(row.timing_mean_cycles, cpuHz),
    row.timing_stdev_cycles, row.timing_stdev_ns ?? toNs(row.timing_stdev_cycles, cpuHz),
    row.timing_min_cycles, row.timing_min_ns ?? toNs(row.timing_min_cycles, cpuHz),
    row.timing_max_cycles, row.timing_max_ns ?? toNs(row.timing_max_cycles, cpuHz),
    row.timing_first_cycles, row.timing_first_ns ?? toNs(row.timing_first_cycles, cpuHz),
    ...Object.values(row.timing_subsequent ?? {}),
  ].filter(finite);
  return [
    row.board, row.operation, row.case_id, row.index, "#" + row.index, row.status,
    row.a, row.b, row.expected, row.actual, row.immediate,
    register(row.rd), register(row.rs1), register(row.rs2), sourceFile(row), row.source_line,
    row.test_description, row.description, descriptions[row.operation], row.timing_sum_cycles,
    row.timing_sum_sq_cycles, ...measurements, ...measurements.map(num),
  ].filter(present).join(" ").toLowerCase();
}
const searchIndex = cases.map(searchText);
const boardFilter = el("board-filter");
const operationFilter = el("operation-filter");
const search = el("case-filter");
function appendOptions(select, values) {
  for (const value of new Set(values.filter(present))) {
    const option = node("option", value);
    option.value = value;
    select.append(option);
  }
}
appendOptions(boardFilter, [...boards.map((b) => b.board), ...cases.map((r) => r.board)]);
appendOptions(operationFilter, [...groupRows.map((r) => r.group.operation), ...cases.map((r) => r.operation)]);
let filtered = [];
let page = 0;
function filter() {
  const board = boardFilter.value;
  const operation = operationFilter.value;
  const terms = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const groups = el("group-rows");
  groups.replaceChildren();
  for (const entry of groupRows) {
    const g = entry.group;
    if ((board && entry.board !== board) || (operation && g.operation !== operation)) continue;
    const row = node("tr");
    const open = button(g.operation, "Show " + entry.board + " " + g.operation + " cases");
    open.addEventListener("click", () => selectGroup(entry.board, g.operation));
    const cell = node("td");
    cell.append(open);
    row.append(node("td", entry.board), cell, statusCell(g.status));
    addDataCells(row, [ratio(g)]);
    groups.append(row);
  }
  if (!groups.hasChildNodes()) blankRow(groups, 4, "No groups match these filters.");
  filtered = cases.filter((r, i) => (!board || r.board === board) && (!operation || r.operation === operation)
    && terms.every((term) => searchIndex[i].includes(term)));
  page = 0;
  showPage();
}
function showPage() {
  const start = page * pageSize;
  const rows = filtered.slice(start, start + pageSize);
  const body = el("case-rows");
  body.replaceChildren();
  for (const record of rows) {
    const id = record.case_id ?? "Case " + record.index;
    const row = node("tr");
    const open = button("Detail", "Detail for " + record.board + " " + record.operation + " " + id);
    open.addEventListener("click", () => showCase(record));
    const cell = node("td");
    cell.append(open);
    const cpuHz = boardByLabel.get(record.board)?.timing_cpu_hz;
    const mean = record.timing_mean_ns ?? toNs(record.timing_mean_cycles, cpuHz);
    const sd = record.timing_stdev_ns ?? toNs(record.timing_stdev_cycles, cpuHz);
    row.append(node("td", record.board + " · " + record.operation), node("td", "#" + record.index + " " + id), statusCell(record.status));
    addDataCells(row, [num(record.timing_samples), num(mean), Number(record.timing_samples) >= 2 ? num(sd) : none]);
    row.append(cell);
    body.append(row);
  }
  if (!rows.length) blankRow(body, 7, "No retained cases match these filters.");
  el("page-status").textContent = rows.length
    ? num(start + 1) + "–" + num(start + rows.length) + " of " + num(filtered.length) + " matching cases"
    : "0 matching cases";
  el("previous-page").disabled = page === 0;
  el("next-page").disabled = start + pageSize >= filtered.length;
}
boardFilter.addEventListener("change", filter);
operationFilter.addEventListener("change", filter);
search.addEventListener("input", filter);
el("previous-page").addEventListener("click", () => { page -= 1; showPage(); });
el("next-page").addEventListener("click", () => { page += 1; showPage(); });
showOverview();
filter();
</script>
</body>
</html>
"""
