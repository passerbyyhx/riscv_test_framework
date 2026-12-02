/* Local console UI. All execution evidence comes from the HTTP services. */
(() => {
  "use strict";
  const APP_NAME = "RISC-V Tests";
  const $ = (id) => document.getElementById(id);
  const state = {
    token: "", features: {}, groups: [], catalogId: "", selectedGroups: new Set(),
    devices: [], selectedDevices: new Set(), profiles: [], jobs: [], selectedJob: "",
    events: new Map(), renderedJobId: "", reports: [], reportsHaveMore: false, reportListGeneration: 0,
    report: null, reportId: "", reportOpenGeneration: 0, casePage: 0,
    databaseReports: [], databaseHistoryId: "", databaseHistoryNext: 0, databaseHistoryGeneration: 0,
    assets: [], connections: [], catalogFile: null, downloadedCatalog: null,
    currentView: "run", online: false, refreshing: false, polling: false, lastDeviceScan: 0,
    dependencyProfiles: new Map(), latestRevision: "", jobsGeneration: 0,
  };
  const PAGE_SIZE = 100;
  const ACTIVE = new Set(["QUEUED", "RUNNING", "STARTING", "PENDING", "WAITING_RESOURCES", "CANCELLATION_REQUESTED", "RECOVERING"]);
  const COMPLETE = new Set(["PASS", "COMPLETED", "COMPLETE", "DONE", "SUCCEEDED", "SUCCESS"]);
  const PAGES = {
    run: {title: "Run tests", icon: "▷"}, jobs: {title: "Activity", icon: "≋"},
    reports: {title: "Reports", icon: "▤"}, devices: {title: "Devices & models", icon: "◇"},
    assets: {title: "Test assets", icon: "⌘"}, dependencies: {title: "Dependencies", icon: "⊞"},
    database: {title: "Test database", icon: "▱"},
  };
  const ACTIONS = {
    check: {label: "Check readiness", summary: "Missing dependencies, paths and ownership.", help: "Checks: Missing dependencies, paths and ownership.\n\nResult: COMPLETED may still report NOT_READY."},
    install: {label: "Install managed dependencies", summary: "Selected profile; ownership rules apply. External environments preserved.", help: "Scope: Selected profile; changes require permitted ownership.\n\nPreserved: Existing external environments."},
    clear: {label: "Clear installed dependencies", summary: "Confirm profile and exact path; permanent deletion of exclusively owned environments only. Reports, logs, device registrations, credentials and external SDKs preserved.", help: "Confirmation: Selected profile and exact environment path; permanent deletion.\n\nScope: Exclusively owned installed environment.\nPreserved: Reports, logs, device registrations, credentials and external SDKs."},
  };
  const DEPENDENCY_PROFILES = {core: "Core framework", native: "Native board execution", upstream: "Upstream ACT4", ui: "Console environment", all: "All dependencies"};
  const dependencyProfileLabel = profile => DEPENDENCY_PROFILES[profile] || friendly(profile);
  const HELP = {
    "run-mode": ["Test source", "Native: Compile and execute selected groups on selected boards.\n\nUploaded asset: Its declared execution contract.\n\nOffline self-test: Console workflow only; no hardware verification."],
    "timing-repeats": ["Samples per case", "Range: 1–10,000 samples per case.\nStatistics: Separate for each case and target."],
    "parallel-run": ["Parallel boards", "Parallel: Independent boards execute concurrently.\nSerial: One selected board at a time."],
    "reconnect-attempts": ["Automatic reconnect attempts", "Limit: 0–10 retries after a lost connection.\nRecovery: No restart or reflash."],
    "allow-reset": ["Automatic restart", "Automatic restart: Disabled.\nReconnection: No restart or reflash."],
    "dependency-profile": ["Dependency profile", "Core: Framework Python environment.\nNative: Board tools.\n\nUpstream: ACT4 tools.\nConsole: Launcher-managed.\n\nAll: Checks each profile; installs eligible missing dependencies.\nClear: Select an individual profile."],
    "dependency-states": ["Task status and environment readiness", ["Task status: Worker state.\nReadiness: Environment availability.", "COMPLETED: Task finished; check readiness separately.\nBLOCKED: Action cannot proceed.\nUNKNOWN: Readiness not established.", ...Object.values(ACTIONS).map(action => `${action.label}: ${action.summary}`)].join("\n\n")],
  };
  let tooltipSequence = 0, activeTooltip = null, helpWired = false;

  function helpTip(label, explanation) {
    const id = `help-tip-${++tooltipSequence}`;
    const paragraphs = text(explanation, "").split(/\r?\n\s*\r?\n/).map(paragraph => paragraph.trim()).filter(Boolean);
    const bubble = el("span", {id, class: "tooltip-content", role: "tooltip", hidden: true}, paragraphs.map(paragraph => el("span", {class: "tooltip-paragraph", text: paragraph})));
    const trigger = el("button", {type: "button", class: "help-trigger", text: "?", "aria-label": `Help: ${label}`, "aria-describedby": id});
    const wrapper = el("span", {class: "help-tip"}, [trigger, bubble]);
    let pinned = false, closeTimer = null;
    const cancelClose = () => { if (closeTimer !== null) clearTimeout(closeTimer); closeTimer = null; };
    const close = () => { cancelClose(); pinned = false; bubble.hidden = true; if (activeTooltip?.wrapper === wrapper) activeTooltip = null; };
    const position = () => {
      const viewportWidth = document.documentElement.clientWidth || window.innerWidth;
      const viewportHeight = document.documentElement.clientHeight || window.innerHeight;
      if (!viewportWidth || !trigger.getBoundingClientRect) return;
      const margin = 12, gap = 7;
      bubble.style.maxWidth = `${Math.min(300, viewportWidth - margin * 2)}px`;
      const anchor = trigger.getBoundingClientRect(), bounds = bubble.getBoundingClientRect();
      const width = Math.min(bounds.width, viewportWidth - margin * 2);
      const left = Math.max(margin, Math.min(anchor.left, viewportWidth - width - margin));
      const below = anchor.bottom + gap;
      const top = viewportHeight && below + bounds.height > viewportHeight - margin ? Math.max(margin, anchor.top - bounds.height - gap) : below;
      bubble.style.left = `${left}px`; bubble.style.right = "auto"; bubble.style.top = `${top}px`;
    };
    const open = () => { cancelClose(); if (activeTooltip?.wrapper !== wrapper) activeTooltip?.close(); bubble.hidden = false; position(); activeTooltip = {wrapper, close}; };
    const scheduleClose = () => { cancelClose(); if (!pinned && document.activeElement !== trigger) closeTimer = setTimeout(close, 150); };
    trigger.addEventListener("focus", open);
    trigger.addEventListener("blur", close);
    trigger.addEventListener("click", () => { if (pinned) close(); else { open(); pinned = true; } });
    trigger.addEventListener("keydown", (event) => { if (event.key === "Escape") { close(); event.preventDefault(); } });
    wrapper.addEventListener("pointerenter", open);
    wrapper.addEventListener("pointerleave", scheduleClose);
    bubble.addEventListener("pointerenter", cancelClose);
    bubble.addEventListener("pointerleave", scheduleClose);
    if (!helpWired) {
      document.addEventListener("pointerdown", (event) => { if (activeTooltip && !activeTooltip.wrapper.contains(event.target)) activeTooltip.close(); });
      document.addEventListener("keydown", (event) => { if (event.key === "Escape") activeTooltip?.close(); });
      document.addEventListener("scroll", (event) => { if (activeTooltip && !activeTooltip.wrapper.contains(event.target)) activeTooltip.close(); }, true);
      window.addEventListener("resize", () => activeTooltip?.close());
      helpWired = true;
    }
    return wrapper;
  }
  const SIDEBAR_PREFERENCE = "riscv-console-sidebar-collapsed";
  function setSidebarCollapsed(collapsed, persist = false) {
    document.body.classList.toggle("sidebar-collapsed", collapsed);
    const button = $("sidebar-toggle"), label = collapsed ? "Expand sidebar" : "Collapse sidebar";
    button.setAttribute("aria-controls", "console-sidebar");
    button.setAttribute("aria-expanded", String(!collapsed));
    button.setAttribute("aria-label", label); button.setAttribute("title", label);
    for (const link of document.querySelectorAll(".nav-link")) {
      const title = PAGES[link.dataset.view]?.title;
      if (title) { link.setAttribute("aria-label", title); link.setAttribute("title", title); }
    }
    if (persist) { try { localStorage.setItem(SIDEBAR_PREFERENCE, String(collapsed)); } catch (_) {} }
  }
  function initializeSidebar() {
    let collapsed = false;
    try { collapsed = localStorage.getItem(SIDEBAR_PREFERENCE) === "true"; } catch (_) {}
    setSidebarCollapsed(collapsed);
  }
  function initializeDefinitions() {
    $("brand-title").textContent = APP_NAME;
    for (const [name, definition] of Object.entries(PAGES)) {
      $(`${name}-title`).textContent = definition.title;
      for (const label of document.querySelectorAll(`[data-page-title="${name}"]`)) label.textContent = definition.title;
    }
    for (const [name, definition] of Object.entries(ACTIONS)) $(`dependency-${name}`).textContent = definition.label;
    for (const option of document.querySelectorAll("#dependency-profile option")) if (DEPENDENCY_PROFILES[option.value]) option.textContent = DEPENDENCY_PROFILES[option.value];
    for (const [id, [label, explanation]] of Object.entries(HELP)) {
      const host = $(`${id}-help-control`);
      if (host) host.replaceChildren(helpTip(label, explanation));
    }
    for (const [name, definition] of Object.entries(ACTIONS)) {
      const host = $(`dependency-${name}-help-control`);
      if (host) host.replaceChildren(helpTip(definition.label, definition.help));
    }
  }

  function el(tag, attrs = {}, children = []) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs)) {
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = text(value);
      else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
      else if (value !== null && value !== undefined && value !== false) {
        if (key in node && !key.startsWith("aria-") && !key.startsWith("data-")) node[key] = value;
        else node.setAttribute(key, value === true ? "" : String(value));
      }
    }
    for (const child of Array.isArray(children) ? children : [children]) {
      if (child !== null && child !== undefined) node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }
  function text(value, fallback = "—") {
    if (value === null || value === undefined || value === "") return fallback;
    if (typeof value === "object") return JSON.stringify(value);
    return String(value);
  }
  function json(value) {
    return JSON.stringify(value, (key, item) => /^(password|token|secret|connection_string|dsn)$/i.test(key) && item ? "[redacted]" : item, 2);
  }
  function asList(value, key) {
    if (Array.isArray(value)) return value;
    if (value && Array.isArray(value[key])) return value[key];
    return [];
  }
  function identifier(value) { return String(value?.id ?? value?.job_id ?? value?.report_id ?? value?.run_id ?? ""); }
  function friendly(key) { return String(key).replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()); }
  function date(value) {
    if (!value) return "Time not recorded";
    const parsed = new Date(value);
    if (Number.isNaN(parsed.getTime())) return String(value);
    const pad = number => String(number).padStart(2, "0");
    return `${String(parsed.getFullYear()).padStart(4, "0")}-${pad(parsed.getMonth() + 1)}-${pad(parsed.getDate())} ${pad(parsed.getHours())}:${pad(parsed.getMinutes())}:${pad(parsed.getSeconds())}`;
  }
  function pill(value) {
    const status = text(value, "UNKNOWN").toUpperCase();
    let kind = "subtle";
    if (COMPLETE.has(status) || ["CONNECTED", "USER_REGISTERED", "SYNCED", "READY"].includes(status)) kind = "success";
    else if (["FAIL", "ERROR", "FAILED", "TIMEOUT", "DISCONNECTED"].includes(status)) kind = "error";
    else if (ACTIVE.has(status)) kind = "info";
    else if (["UNVERIFIED", "UNKNOWN", "CANDIDATE", "BLOCKED", "NOT_READY", "UNSUPPORTED", "PENDING_SYNC", "PARTIAL", "UNCONFIGURED"].includes(status)) kind = "warning";
    return el("span", {class: `pill ${kind}`, text: status.replace(/_/g, " ")});
  }
  function empty(message) { return el("p", {class: "empty-inline", text: message}); }
  function toast(message, kind = "info") {
    const card = el("div", {class: `toast ${kind}`, role: kind === "error" ? "alert" : "status"}, [el("span", {text: message}), el("button", {type: "button", "aria-label": "Dismiss notification", text: "×", onclick: () => card.remove()})]);
    $("notifications").append(card);
    if (kind !== "error") setTimeout(() => card.remove(), 6500);
  }
  function setOnline(online) {
    state.online = online;
    $("connection-dot").className = `status-dot ${online ? "online" : "offline"}`;
    const label = online ? "Service connected" : "Reconnecting…";
    $("connection-label").textContent = label;
    $("connection-dot").setAttribute("aria-label", label); $("connection-dot").setAttribute("title", label);
  }
  function applyFeatures(features) {
    state.features = features || {};
    for (const node of document.querySelectorAll("[data-feature]")) {
      const enabled = state.features[node.dataset.feature] === true;
      node.hidden = !enabled;
      if (node.dataset.feature === "all_dependencies") node.disabled = !enabled;
    }
    if (state.features.all_dependencies !== true && $("dependency-profile").value === "all") { $("dependency-profile").value = "core"; if (state.currentView === "dependencies") renderDependencies(); }
    if (state.features.database !== true) {
      if ($("report-source-filter").value === "database") $("report-source-filter").value = "";
      if (state.currentView === "database") showView("database");
    }
  }
  async function session() {
    const response = await fetch("/api/session", {cache: "no-store", credentials: "same-origin"});
    if (!response.ok) throw new Error(`Session unavailable (${response.status})`);
    const data = await response.json();
    state.token = data.token;
    applyFeatures(data.features);
    $("server-version").textContent = `Framework ${text(data.version, "version unavailable")}`;
    $("footer-version").textContent = text(data.version, "");
    setOnline(true);
    return data;
  }
  async function api(path, options = {}, retried = false) {
    const method = options.method || "GET";
    const headers = new Headers(options.headers || {});
    if (!/^(GET|HEAD|OPTIONS)$/.test(method)) headers.set("X-Console-Token", state.token);
    let body = options.body;
    if (body !== undefined && !(body instanceof FormData)) {
      headers.set("Content-Type", "application/json");
      body = JSON.stringify(body);
    }
    let response;
    try {
      response = await fetch(path, {...options, method, headers, body, credentials: "same-origin", cache: "no-store"});
      setOnline(true);
    } catch (_) {
      setOnline(false);
      throw new Error("The local service is unavailable. Existing jobs may still be running; reconnect before starting another run.");
    }
    if (response.status === 403 && !retried && method !== "GET") {
      await session();
      return api(path, options, true);
    }
    const data = response.headers.get("content-type")?.includes("application/json") ? await response.json() : await response.text();
    if (!response.ok) {
      const reason = typeof data === "string" ? data : data.detail || data.message || data.error || `Request failed (${response.status})`;
      throw new Error(typeof reason === "string" ? reason : JSON.stringify(reason));
    }
    return data;
  }
  async function action(button, callback) {
    const previous = button.disabled;
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    $("busy-announcer").textContent = `${button.textContent.trim()} in progress`;
    try { return await callback(); }
    catch (error) { toast(error.message || String(error), "error"); return null; }
    finally {
      button.disabled = previous;
      if (button.id === "upload-assets") button.disabled = !$("asset-files").files.length;
      if (button.id === "cancel-job") button.disabled = state.jobs.find((job) => identifier(job) === state.selectedJob)?.status === "CANCELLATION_REQUESTED";
      if (button.id?.startsWith("dependency-")) renderDependencies();
      button.removeAttribute("aria-busy"); $("busy-announcer").textContent = "";
    }
  }
  function on(id, event, callback) {
    $(id).addEventListener(event, callback);
  }
  function showView(name) {
    if (name === "database" && state.features.database !== true) {
      name = "run";
      if (location.hash === "#database") location.hash = "#run";
    }
    if (!PAGES[name]) name = "run";
    activeTooltip?.close();
    state.currentView = name;
    for (const view of document.querySelectorAll(".view")) { view.hidden = view.id !== `view-${name}`; view.classList.toggle("active", !view.hidden); }
    for (const link of document.querySelectorAll(".nav-link")) {
      link.classList.toggle("active", link.dataset.view === name);
      if (link.dataset.view === name) link.setAttribute("aria-current", "page"); else link.removeAttribute("aria-current");
    }
    $(`${name}-title`).textContent = PAGES[name].title;
    $("breadcrumb-current").textContent = PAGES[name].title;
    document.title = `${PAGES[name].title} · ${APP_NAME}`;
    if (name === "dependencies") { renderDependencies(); refreshDependencyDetails().catch((e) => toast(e.message, "error")); }
    if (name === "reports") loadReports().catch((e) => toast(e.message, "error"));
    if (name === "assets") loadAssets().catch((e) => toast(e.message, "error"));
    if (name === "database") loadConnections().catch((e) => toast(e.message, "error"));
    if (name === "devices") loadDevices().catch((e) => toast(e.message, "error"));
  }
  function navigate(name) { if (location.hash === `#${name}`) showView(name); else location.hash = name; }

  function parseGroups(raw, groups) {
    if (!raw.trim()) return [];
    const tokens = raw.split(",").map((x) => x.trim());
    if (tokens.some((x) => !/^\d+$/.test(x))) throw new Error("Use group numbers separated by commas, for example 1,5,11.");
    const byNumber = new Map(groups.map((g) => [String(g.index), g.id]));
    const missing = tokens.filter((n) => !byNumber.has(String(Number(n))));
    if (missing.length) throw new Error(`Unknown group number${missing.length > 1 ? "s" : ""}: ${missing.join(", ")}. Use the displayed catalog.`);
    return [...new Set(tokens.map((n) => byNumber.get(String(Number(n)))))];
  }
  function renderGroups() {
    const container = $("group-list");
    container.replaceChildren();
    if (!state.groups.length) container.append(empty("No instruction groups are available. Check the framework catalog."));
    for (const group of state.groups) {
      const box = el("input", {type: "checkbox", checked: state.selectedGroups.has(group.id), "aria-label": `Select group ${group.index}: ${group.name}`});
      box.addEventListener("change", () => { if (box.checked) state.selectedGroups.add(group.id); else state.selectedGroups.delete(group.id); updateSelection(); });
      container.append(el("label", {class: "group-choice"}, [box, el("span", {class: "group-copy"}, [el("span", {class: "group-number", text: String(group.index).padStart(2, "0")}), el("span", {class: "group-name", text: group.name}), el("span", {class: "group-caption", text: `${text(group.case_count, "?")} Cases`})])]));
    }
    $("catalog-label").textContent = state.catalogId ? `Numbers refer to this catalog snapshot: ${state.catalogId.slice(0, 12)}.` : "Group numbers refer to the currently displayed catalog.";
    updateSelection();
  }
  async function loadGroups() {
    const data = await api("/api/groups");
    state.groups = asList(data, "groups"); state.catalogId = data.catalog_id || "";
    const valid = new Set(state.groups.map((g) => g.id));
    state.selectedGroups = new Set([...state.selectedGroups].filter((id) => valid.has(id)));
    renderGroups();
  }
  function boardId(device) { return String(device.id ?? device.device_id ?? device.identity_id ?? device.port ?? ""); }
  function boardName(device) { return text(device.alias || device.registration?.alias || device.model || device.name || device.profile?.name, "Model unknown"); }
  function selectedBoards() {
    return state.devices.filter((d) => state.selectedDevices.has(boardId(d))).map((d) => ({profile_id: d.profile_id || d.registration?.profile_id || "", port: d.port || d.device, identity_id: d.identity_id || undefined}));
  }
  function updateSelection() {
    const groups = state.groups.filter((g) => state.selectedGroups.has(g.id));
    const count = groups.reduce((sum, g) => sum + (Number(g.case_count) || 0), 0);
    $("summary-groups").textContent = String(groups.length);
    $("summary-cases").textContent = count.toLocaleString();
    $("summary-boards").textContent = String(selectedBoards().length);
    $("summary-mode").textContent = $("parallel-run").checked ? "Parallel" : "Serial";
    $("group-numbers").value = groups.map((g) => g.index).join(", ");
    $("group-input-error").textContent = "";
    const mode = $("run-mode").value;
    const boards = selectedBoards();
    const chosenAsset = state.assets.find((asset) => identifier(asset) === $("run-asset").value);
    const hardwareAsset = mode === "asset" && chosenAsset?.manifest?.target?.backend === "esp-idf-serial";
    let preview = `${groups.length} group${groups.length === 1 ? "" : "s"} · ${count.toLocaleString()} catalog cases per board.`;
    if (mode === "demo") preview = "Offline console self-test. Exercises the workflow without a physical target. Results are not hardware verification.";
    else if (mode === "asset") preview = `Uploaded asset: ${text($("run-asset").selectedOptions[0]?.textContent, "not selected")}. Target and execution compatibility are checked by the worker.`;
    if (mode === "native" || hardwareAsset) preview += ` ${boards.length} board${boards.length === 1 ? "" : "s"} selected. ${$("parallel-run").checked ? "Independent boards may run in parallel." : "Boards run serially."}`;
    else if (mode === "asset") preview += " Host execution does not use the board selection.";
    if (hardwareAsset) preview += " This action builds firmware, flashes the selected board and reads its serial results.";
    $("run-preview").replaceChildren(el("span", {class: "summary-label", text: "PLAN PREVIEW"}), el("p", {text: preview}));
    $("start-run").replaceChildren(el("span", {"aria-hidden": "true", text: "▷"}), document.createTextNode(mode === "demo" ? " Start offline self-test" : mode === "native" || hardwareAsset ? " Build, flash & run" : " Run uploaded asset"));
  }
  function runRequest() {
    const mode = $("run-mode").value;
    const repeats = Number($("timing-repeats").value);
    if (!Number.isInteger(repeats) || repeats < 1 || repeats > 10000) throw new Error("Samples per case must be an integer from 1 to 10,000.");
    const reconnects = Number($("reconnect-attempts").value);
    if (!Number.isInteger(reconnects) || reconnects < 0 || reconnects > 10) throw new Error("Reconnect attempts must be an integer from 0 to 10.");
    if (mode === "native") state.selectedGroups = new Set(parseGroups($("group-numbers").value, state.groups));
    const request = {mode, groups: state.groups.filter((g) => state.selectedGroups.has(g.id)).map((g) => g.id), boards: selectedBoards(), parallel: $("parallel-run").checked, timing_repeats: repeats, reconnect_attempts: reconnects, auto_reset: false, catalog_id: state.catalogId};
    if (mode === "native") {
      if (!request.groups.length) throw new Error("Select at least one instruction group.");
      if (!request.boards.length) throw new Error("Select at least one connected board.");
      if (request.boards.some((b) => !b.profile_id)) throw new Error("Confirm a model profile for each selected board on the Devices page before running native tests.");
    }
    if (mode === "asset") {
      request.asset_id = $("run-asset").value;
      if (!request.asset_id) throw new Error("Choose an uploaded test asset.");
      const asset = state.assets.find((item) => identifier(item) === request.asset_id);
      if (asset?.manifest?.target?.backend === "esp-idf-serial") {
        if (!request.boards.length) throw new Error("Select a connected target for the uploaded ESP-IDF program. This run will build and flash firmware.");
        if (request.boards.some((board) => !board.profile_id)) throw new Error("Confirm a model profile for each selected board before running an uploaded ESP-IDF program.");
      } else request.boards = [];
    }
    return request;
  }
  async function startRun() {
    const result = await api("/api/runs", {method: "POST", body: runRequest()});
    const job = result.job || result;
    state.selectedJob = identifier(job);
    toast("Run submitted. Inspect Activity for actual execution and validation results.", "success");
    await loadJobs(); navigate("jobs");
  }

  function progressSummary(progress, status) {
    const value = typeof progress === "object" && progress !== null ? progress : {};
    const rawCurrent = value.current ?? value.completed;
    const current = Number(rawCurrent);
    const total = Number(value.total);
    const hasNumber = (number) => (typeof number === "number" || typeof number === "string" && number.trim() !== "") && Number.isFinite(Number(number));
    const known = value.indeterminate !== true && hasNumber(rawCurrent) && hasNumber(value.total) && current >= 0 && total > 0;
    const normalized = text(status, "PENDING").toUpperCase();
    const finished = COMPLETE.has(normalized);
    const active = ACTIVE.has(normalized);
    const statusLabel = {RUNNING: "In progress", WAITING_RESOURCES: "Waiting for resources", CANCELLATION_REQUESTED: "Cancellation requested", PASS: "Passed", FAIL: "Failed"}[normalized] || (finished ? "Completed" : friendly(normalized.toLowerCase()));
    const singularUnit = text(value.unit, "").replace(/_/g, " ");
    const unit = total === 1 ? singularUnit : ({build_step: "build steps", case: "cases", sample: "samples", operation: "operations", profile: "profiles"}[value.unit] || singularUnit);
    const percentage = known ? Math.max(0, Math.min(100, current / total * 100)) : finished ? 100 : 0;
    const caption = known ? `${current.toLocaleString()} / ${total.toLocaleString()}${unit ? ` ${unit}` : ""}` : finished ? "Completed" : statusLabel;
    return {known, normalized, finished, active, percentage, caption, statusLabel};
  }
  function progressNode(progress, status, title = "Progress") {
    const {known, normalized, finished, active, percentage, caption} = progressSummary(progress, status);
    const fill = el("div", {class: "progress-fill", style: `width:${percentage}%`});
    const track = el("div", {class: `progress-track${!known && active ? " indeterminate" : ""}${finished ? " finished" : ""}${["FAIL", "ERROR", "FAILED", "TIMEOUT"].includes(normalized) ? " failed" : ""}`, role: "progressbar", "aria-label": title});
    if (known || finished) { track.setAttribute("aria-valuemin", "0"); track.setAttribute("aria-valuemax", "100"); track.setAttribute("aria-valuenow", String(Math.round(percentage))); }
    track.append(fill);
    return el("div", {class: "progress-block"}, [el("div", {class: "progress-label"}, [el("span", {text: title}), el("span", {text: caption})]), track]);
  }
  function jobTitle(job) {
    if (job.kind === "maintenance") return `${ACTIONS[job.request?.action]?.label || "Dependency operation"} · ${text(job.request?.profile, "Unknown profile")}`;
    return text(job.title || job.name || friendly(job.kind || "Test run"));
  }
  function activitySummary(job) {
    const result = job.maintenance_result;
    if (result) return [result.status && friendly(result.status), result.reason, result.missing?.length && `Missing: ${result.missing.join(", ")}`].filter(Boolean).join(" · ");
    return text(job.error?.message || job.error || job.summary || job.message || job.phase, "No summary recorded");
  }
  function renderLatestActivities() {
    const jobs = state.jobs.slice(0, 5);
    const revision = JSON.stringify(jobs);
    if (revision === state.latestRevision) return;
    state.latestRevision = revision;
    const container = $("latest-job-content");
    $("latest-activity-count").textContent = `${jobs.length} recent`;
    // Update existing rows so polling never discards a focused detail button.
    const existing = new Map([...container.children].map((row) => [row.dataset?.jobId, row]));
    const rows = jobs.map((job) => {
      const id = identifier(job);
      let row = existing.get(id);
      if (!row) {
        row = el("article", {class: "activity-row", "data-job-id": id});
        row.append(el("div", {class: "activity-row-copy"}), el("button", {type: "button", class: "button quiet small", text: "View details", onclick: () => { state.selectedJob = id; navigate("jobs"); selectJob(id); }}));
      }
      row.children[0].replaceChildren(el("div", {class: "record-title"}, [el("strong", {text: jobTitle(job)}), pill(job.status)]), el("p", {class: "record-caption", text: `${friendly(job.kind || job.request?.mode || "run")} · ${text(job.request?.profile || job.request?.mode, "Test run")} · ${date(job.created_at || job.started_at)}`}), el("p", {class: "help", text: activitySummary(job)}));
      return row;
    });
    const focused = document.activeElement;
    const restoreFocus = focused && container.contains(focused);
    container.replaceChildren(...(rows.length ? rows : [empty("No activities yet. Start a run or check dependencies to see recent work.")]));
    if (restoreFocus && container.contains(focused)) focused.focus({preventScroll: true});
  }
  const JOB_FILTER_DEFAULTS = {status: "all", kind: "all", profile: "all", group: "all", query: ""};
  const JOB_FILTER_CONTROLS = {status: "jobs-status-filter", kind: "jobs-kind-filter", profile: "jobs-profile-filter", group: "jobs-group-filter", query: "jobs-search"};
  const jobVisibility = {
    filters: {...JOB_FILTER_DEFAULTS}, filtersExpanded: false, hiddenIds: new Set(),
    storageKey: "", loaded: false, loading: null, storageNote: "", pendingIds: [],
  };
  const HIDEABLE_JOB_STATUSES = new Set(["PASS", "FAIL", "FAILED", "ERROR", "TIMEOUT", "CANCELLED", "CANCELED", "BLOCKED", "NO_TESTS", "INTERRUPTED", "UNSUPPORTED", ...COMPLETE]);
  function hideableJob(job) {
    return !job.reconciliation_required && HIDEABLE_JOB_STATUSES.has(String(job.status).toUpperCase());
  }
  function availableActivityJobs() {
    // A stored preference can never conceal a job that is active or unresolved.
    return state.jobs.filter(job => !jobVisibility.hiddenIds.has(identifier(job)) || !hideableJob(job));
  }
  function activityProfileIds(job) {
    return [...new Set([job.request?.profile, ...(job.request?.boards || []).map(board => board.profile_id)]
      .filter(value => typeof value === "string" && value))];
  }
  function activityGroupIds(job) {
    return Array.isArray(job.request?.groups) ? job.request.groups.filter(value => typeof value === "string" && value) : [];
  }
  function renderActivityFilterOptions(id, allLabel, values, selected, labels = new Map()) {
    const choices = [...new Set(values)].sort().map(value => [value, labels.get(value) || value]);
    // Keep an existing choice explicit if a refresh no longer contains its jobs.
    if (selected !== "all" && !choices.some(([value]) => value === selected)) choices.push([selected, `${selected} (not in current jobs)`]);
    choices.unshift(["all", allLabel]);
    const control = $(id), revision = JSON.stringify(choices);
    if (control.dataset.optionsRevision !== revision) {
      control.replaceChildren(...choices.map(([value, label]) => el("option", {value, text: label})));
      control.dataset.optionsRevision = revision;
    }
    control.value = selected;
  }
  function renderJobFilterControls() {
    const {filters, filtersExpanded} = jobVisibility;
    const labels = new Map(state.profiles.map(profile => [profile.id, profile.name]));
    for (const job of state.jobs) for (const board of job.request?.boards || []) {
      if (board.profile_id && board.snapshot?.name && !labels.has(board.profile_id)) labels.set(board.profile_id, board.snapshot.name);
    }
    renderActivityFilterOptions("jobs-profile-filter", "All profiles", state.jobs.flatMap(activityProfileIds), filters.profile, labels);
    renderActivityFilterOptions("jobs-group-filter", "All instruction groups", state.jobs.flatMap(activityGroupIds), filters.group);
    const count = Object.keys(JOB_FILTER_DEFAULTS).filter(key => key === "query" ? filters[key].trim() : filters[key] !== "all").length;
    $("jobs-filter-toggle").textContent = `Filter (${count})`;
    $("jobs-filter-toggle").setAttribute("aria-expanded", String(filtersExpanded));
    $("jobs-filter-panel").hidden = !filtersExpanded;
    $("jobs-clear-filters").disabled = count === 0;
  }
  function matchingActivityJobs() {
    const {status, kind, profile, group, query} = jobVisibility.filters;
    const search = query.trim().toLocaleLowerCase();
    return availableActivityJobs().filter(job => {
      const value = String(job.status).toUpperCase();
      if (status === "active" ? !ACTIVE.has(value) : status === "finished" ? !hideableJob(job) : status !== "all" && status !== value) return false;
      if (kind !== "all" && kind !== job.kind) return false;
      if (profile !== "all" && !activityProfileIds(job).includes(profile)) return false;
      if (group !== "all" && !activityGroupIds(job).includes(group)) return false;
      const words = [identifier(job), jobTitle(job), activitySummary(job), job.kind, job.status,
        ...activityProfileIds(job), job.request?.mode, ...activityGroupIds(job)].join(" ").toLocaleLowerCase();
      return !search || words.includes(search);
    });
  }
  function renderJobStorageNote() {
    $("jobs-storage-notice").textContent = jobVisibility.storageNote;
    $("jobs-storage-notice").hidden = !jobVisibility.storageNote;
  }
  async function loadJobVisibility() {
    if (jobVisibility.loaded) return;
    if (jobVisibility.loading) return jobVisibility.loading;
    jobVisibility.loading = (async () => {
      try {
        const health = await api("/api/health");
        if (typeof health.project_fingerprint !== "string" || !health.project_fingerprint) throw new Error("Project identity unavailable");
        jobVisibility.storageKey = `riscv-console-hidden-jobs:${health.project_fingerprint}`;
        const stored = localStorage.getItem(jobVisibility.storageKey);
        const ids = stored === null ? [] : JSON.parse(stored);
        if (!Array.isArray(ids) || ids.some(id => typeof id !== "string")) throw new Error("Invalid saved Activity preferences");
        jobVisibility.hiddenIds = new Set(ids);
      } catch (_) {
        jobVisibility.storageKey = "";
        jobVisibility.storageNote = "Session only: Activity visibility preferences could not be read or saved for this project.";
      }
      jobVisibility.loaded = true;
      renderJobStorageNote();
    })();
    try { await jobVisibility.loading; } finally { jobVisibility.loading = null; }
  }
  function saveJobVisibility() {
    try {
      if (!jobVisibility.storageKey) throw new Error("Project storage unavailable");
      localStorage.setItem(jobVisibility.storageKey, JSON.stringify([...jobVisibility.hiddenIds]));
      jobVisibility.storageNote = "";
      return true;
    } catch (_) {
      jobVisibility.storageNote = "Session only: Activity visibility changes could not be saved in this browser. Reloading may show these jobs again.";
      return false;
    } finally { renderJobStorageNote(); }
  }
  function applyJobFilters() {
    jobVisibility.filters = Object.fromEntries(Object.entries(JOB_FILTER_CONTROLS).map(([key, id]) => [key, $(id).value || JOB_FILTER_DEFAULTS[key]]));
    renderJobs();
  }
  function clearJobFilters() {
    jobVisibility.filters = {...JOB_FILTER_DEFAULTS};
    for (const [key, id] of Object.entries(JOB_FILTER_CONTROLS)) $(id).value = JOB_FILTER_DEFAULTS[key];
    renderJobs();
  }
  function closeJobClear() {
    jobVisibility.pendingIds = [];
    if ($("jobs-clear-dialog").open) $("jobs-clear-dialog").close();
    $("jobs-clear").focus();
  }
  function requestJobClear() {
    const jobs = matchingActivityJobs().filter(hideableJob);
    if (!jobs.length) return;
    jobVisibility.pendingIds = jobs.map(identifier);
    const {status, kind, profile, group, query} = jobVisibility.filters;
    const scope = `${status === "all" ? "all statuses" : status}, ${kind === "all" ? "all job types" : kind}, ${profile === "all" ? "all profiles" : `profile ${profile}`}, ${group === "all" ? "all instruction groups" : `instruction group ${group}`}${query.trim() ? `, search “${query.trim()}”` : ""}`;
    const recordedDates = jobs.map(job => job.created_at || job.started_at).filter(value => Number.isFinite(Date.parse(value))).sort((a, b) => Date.parse(a) - Date.parse(b));
    const range = recordedDates.length ? ` Recorded dates: ${date(recordedDates[0])} – ${date(recordedDates[recordedDates.length - 1])}.` : "";
    $("jobs-clear-description").textContent = `Remove ${jobs.length} finished matching jobs from this browser's Activity list (${scope})?${range} Reports and logs are kept. Running and unresolved jobs are not removed.`;
    $("jobs-clear-confirm").textContent = `Clear ${jobs.length} jobs`;
    $("jobs-clear-dialog").showModal();
    $("jobs-clear-cancel").focus();
  }
  function confirmJobClear() {
    const approved = new Set(jobVisibility.pendingIds);
    // Recheck after polling: hide only the approved matching jobs that remain finished.
    const ids = matchingActivityJobs().filter(job => approved.has(identifier(job)) && hideableJob(job)).map(identifier);
    for (const id of ids) jobVisibility.hiddenIds.add(id);
    const persisted = ids.length && saveJobVisibility();
    const selectedRemoved = ids.includes(state.selectedJob);
    if (selectedRemoved) { state.selectedJob = ""; state.renderedJobId = ""; }
    closeJobClear();
    renderJobs();
    if (selectedRemoved) {
      $("job-detail-title").textContent = "Job details";
      $("cancel-job").hidden = true;
      $("job-detail").replaceChildren(empty("Select an activity to inspect its preserved progress and logs."));
      if (state.currentView === "jobs" && state.selectedJob) loadJobDetail().catch(error => toast(error.message, "error"));
    }
    toast(ids.length ? `${ids.length} finished jobs removed from Activity. Reports and logs were kept.${persisted ? "" : " Session only: this change could not be saved."}` : "No approved matching jobs remain finished; nothing was removed.", "info");
  }
  function renderJobs() {
    $("jobs-count").textContent = String(state.jobs.filter((j) => ACTIVE.has(String(j.status).toUpperCase())).length);
    renderJobFilterControls();
    const available = availableActivityJobs(), jobs = matchingActivityJobs();
    $("job-list-count").textContent = `${jobs.length} / ${available.length}`;
    $("jobs-filter-summary").textContent = `Showing ${jobs.length} of ${available.length} jobs${state.jobs.length > available.length ? ` · ${state.jobs.length - available.length} hidden in this browser` : ""}`;
    $("jobs-clear").disabled = !jobs.some(hideableJob);
    renderJobStorageNote();
    const list = $("job-list"); list.replaceChildren();
    if (!jobs.length) list.append(empty(state.jobs.length ? "No jobs match the current Activity filters and visibility preferences." : "No jobs yet. Start a run or a dependency check."));
    if (!state.selectedJob && jobs.length) state.selectedJob = identifier(jobs[0]);
    for (const job of jobs) {
      const id = identifier(job);
      list.append(el("button", {type: "button", class: `record-button${state.selectedJob === id ? " selected" : ""}`, onclick: () => selectJob(id)}, [el("div", {class: "record-title"}, [el("strong", {text: jobTitle(job)}), pill(job.status)]), el("span", {class: "record-caption", text: `${date(job.created_at || job.started_at)} · ${id.slice(0, 18)}`}), ...(ACTIVE.has(String(job.status).toUpperCase()) ? [progressNode(job.progress, job.status, friendly(job.phase || "Waiting"))] : [])]));
    }
    renderLatestActivities();
  }
  async function loadJobs() {
    const generation = ++state.jobsGeneration;
    const [data] = await Promise.all([api("/api/jobs"), loadJobVisibility()]);
    if (generation !== state.jobsGeneration) return;
    state.jobs = asList(data, "jobs");
    renderJobs();
    discoverDependencyJobs();
    await refreshDependencyDetails();
    if (state.selectedJob && state.currentView === "jobs" && !state.events.get(state.selectedJob)?.terminalLoaded) await loadJobDetail();
  }
  async function selectJob(id) { state.selectedJob = id; renderJobs(); await loadJobDetail().catch((e) => toast(e.message, "error")); }
  function eventText(event) {
    const prefix = `${event.timestamp ? date(event.timestamp) : `#${text(event.sequence)}`} [${friendly(event.phase || event.kind || "event")}]`;
    if (event.text !== undefined) return `${prefix} ${text(event.text, "")}`;
    if (event.message !== undefined) return `${prefix} ${text(event.message, "")}`;
    if (event.error !== undefined && event.error !== null) return `${prefix} ${text(event.error, "")}`;
    if (event.current !== undefined) return `${prefix} ${progressSummary(event, event.status || "RUNNING").caption}`;
    return `${prefix} ${friendly(event.kind || "event")}${event.status ? ` · ${progressSummary({}, event.status).statusLabel}` : ""}`;
  }
  async function loadJobDetail() {
    const id = state.selectedJob;
    if (!id) return;
    const record = state.events.get(id) || {after: 0, rows: []};
    const [jobData, eventData] = await Promise.all([api(`/api/jobs/${encodeURIComponent(id)}?include_result=false`), api(`/api/jobs/${encodeURIComponent(id)}/events?after=${encodeURIComponent(record.after)}`)]);
    if (id !== state.selectedJob) return;
    const job = jobData.job || jobData;
    for (const event of asList(eventData, "events")) {
      if (Number(event.sequence) > record.after) { record.rows.push(event); record.after = Number(event.sequence); }
    }
    record.rows = record.rows.slice(-500);
    record.terminalLoaded = !ACTIVE.has(String(job.status).toUpperCase()) && asList(eventData, "events").length < 500;
    const visualJob = {...job}; delete visualJob.heartbeat_unix_s;
    const revision = JSON.stringify(visualJob) + ":" + record.after;
    const unchanged = state.renderedJobId === id && record.renderedRevision === revision;
    record.renderedRevision = revision; state.events.set(id, record);
    if (unchanged) return;
    state.renderedJobId = id;
    $("job-detail-title").textContent = jobTitle(job);
    $("cancel-job").hidden = !ACTIVE.has(String(job.status).toUpperCase());
    $("cancel-job").disabled = job.status === "CANCELLATION_REQUESTED";
    const oldLog = $("job-log-output"); const oldScroll = oldLog?.scrollTop || 0;
    const follow = !oldLog || oldLog.scrollHeight - oldLog.scrollTop - oldLog.clientHeight < 35;
    const content = $("job-detail");
    content.replaceChildren(el("div", {class: "job-meta"}, [pill(job.status), el("span", {}, ["Started ", el("strong", {text: date(job.created_at || job.started_at)})]), el("span", {class: "mono", text: id})]), el("div", {class: "stage-list job-current-progress"}, [progressNode(job.progress, job.status, `Current stage · ${friendly(job.phase || "Execution")}`)]));
    const stages = Array.isArray(job.stages) ? job.stages : job.stages && typeof job.stages === "object" ? Object.entries(job.stages).map(([name, value]) => typeof value === "object" ? {name, ...value} : {name, status: value}) : [];
    if (stages.length) {
      const list = el("div", {class: "stage-list"});
      for (const stage of stages) {
        const normalized = String(stage.status || "PENDING").toUpperCase();
        const dot = COMPLETE.has(normalized) ? "done" : ACTIVE.has(normalized) ? "running" : ["FAIL", "ERROR", "FAILED", "TIMEOUT"].includes(normalized) ? "error" : "";
        list.append(el("div", {class: "stage-row job-stage-row"}, [
          el("div", {class: "job-stage-header"}, [el("span", {class: `stage-dot ${dot}`, "aria-hidden": "true"}), el("div", {class: "stage-title"}, [el("span", {text: friendly(stage.name || stage.phase || stage.id || "Stage")}), pill(stage.status)])]),
          ...(stage.progress || stage.current !== undefined ? [progressNode(stage.progress || stage, stage.status, "Stage progress")] : []),
          ...(stage.message ? [el("p", {class: "help", text: stage.message})] : []),
        ]));
      }
      content.append(list);
    }
    if (job.error) content.append(el("div", {class: "inline-notice", text: typeof job.error === "object" ? json(job.error) : job.error}));
    if (job.result || job.report_id) {
      const reportId = job.report_id || identifier(job.result);
      const button = el("button", {type: "button", class: "button secondary small", text: "Inspect result report →", onclick: async () => { await loadReports(); if (reportId) await openReport(reportId); else renderReport(job.result, ""); navigate("reports"); }});
      content.append(el("div", {class: "button-row"}, [button]));
    }
    const children = asList(job, "children");
    if (children.length) {
      const childList = el("div", {class: "validation-list"});
      for (const child of children) childList.append(el("div", {class: "validation-row"}, [el("div", {}, [el("strong", {text: child.title || child.target_id || child.board || identifier(child)}), el("p", {text: child.message || child.error || child.phase || ""})]), pill(child.status)]));
      content.append(childList);
    }
    content.append(el("div", {class: "log-heading"}, ["Event history", el("span", {class: "event-count", text: `${record.rows.length} recent events · through #${record.after}`})]), el("p", {class: "help", text: "Earlier entries are recorded events; current progress is shown above."}));
    const logs = record.rows.map(eventText);
    if (!logs.length && job.logs_tail) logs.push(...(Array.isArray(job.logs_tail) ? job.logs_tail.map(String) : [String(job.logs_tail)]));
    const log = el("pre", {class: "log-output", id: "job-log-output", tabindex: "0", text: logs.length ? logs.join("\n") : "Waiting for persisted events…"});
    content.append(log);
    log.scrollTop = follow ? log.scrollHeight : oldScroll;
    if (job.details) content.append(el("details", {class: "raw-details"}, [el("summary", {text: "Job metadata"}), el("pre", {text: json(job.details)})]));
  }
  async function cancelJob() {
    const result = await api(`/api/jobs/${encodeURIComponent(state.selectedJob)}/cancel`, {method: "POST", body: {}});
    toast(result.message || "Cancellation requested. The worker will report when it has actually stopped.");
    await loadJobs();
  }

  async function loadReports(append = false) {
    const generation = ++state.reportListGeneration;
    const target = Math.max(200, state.reports.length + (append ? 200 : 0));
    const reports = [];
    let hasMore = true;
    while (reports.length < target && hasMore) {
      const data = await api(`/api/reports?limit=200&offset=${reports.length}`);
      if (generation !== state.reportListGeneration) return;
      const page = asList(data, "reports");
      reports.push(...page); hasMore = Boolean(data.has_more) && page.length > 0;
    }
    state.reports = reports; state.reportsHaveMore = hasMore; renderReportLibrary();
  }
  let reportLibraryFiltersExpanded = false, reportReturnId = "";
  const REPORT_LIBRARY_FILTER_FIELDS = ["report-library-status-filter", "report-source-filter", "report-library-board-filter", "report-library-instruction-filter"];
  function reportLibraryMetadata(report) {
    return report.configuration || report.display_metadata || {};
  }
  function reportLibraryBoards(report) {
    const metadata = reportLibraryMetadata(report), boards = metadata.boards || metadata.board_snapshots || [];
    return Array.isArray(boards) ? [...new Set(boards.filter(board => board && typeof board === "object")
      .map(board => board.snapshot?.model || board.snapshot?.name || board.model || board.name || board.profile_id)
      .filter(value => typeof value === "string" && value))] : [];
  }
  function reportLibraryGroups(report) {
    const groups = reportLibraryMetadata(report).groups;
    return Array.isArray(groups) ? groups.filter(value => typeof value === "string" && value) : [];
  }
  function renderReportLibraryOptions(id, values) {
    const select = $(id), selected = select.value || "";
    const choices = [...new Set(values)].sort().map(value => [value, value]);
    if (selected && !choices.some(([value]) => value === selected)) choices.push([selected, `${selected} (not in loaded reports)`]);
    choices.unshift(["", "All"]);
    const revision = JSON.stringify(choices);
    if (select.getAttribute("data-options-revision") !== revision) {
      select.replaceChildren(...choices.map(([value, label]) => el("option", {value, text: label})));
      select.setAttribute("data-options-revision", revision);
    }
    select.value = selected;
  }
  function renderReportLibraryFilters() {
    renderReportLibraryOptions("report-library-status-filter", state.reports.map(report => String(report.status || "UNKNOWN").toUpperCase()));
    renderReportLibraryOptions("report-library-board-filter", state.reports.flatMap(reportLibraryBoards));
    renderReportLibraryOptions("report-library-instruction-filter", state.reports.flatMap(reportLibraryGroups));
    const count = REPORT_LIBRARY_FILTER_FIELDS.filter(id => $(id).value).length + ($("report-search").value.trim() ? 1 : 0);
    $("report-library-filter-toggle").textContent = `Filter (${count})`;
    $("report-library-filter-toggle").setAttribute("aria-expanded", String(reportLibraryFiltersExpanded));
    $("report-library-filter-panel").hidden = !reportLibraryFiltersExpanded;
    $("report-library-filter-clear").disabled = count === 0;
  }
  function wireReportLibraryControls() {
    on("report-search", "input", renderReportLibrary);
    for (const id of REPORT_LIBRARY_FILTER_FIELDS) on(id, "change", renderReportLibrary);
    on("report-library-filter-toggle", "click", () => { reportLibraryFiltersExpanded = !reportLibraryFiltersExpanded; renderReportLibraryFilters(); });
    on("report-library-filter-clear", "click", () => { for (const id of [...REPORT_LIBRARY_FILTER_FIELDS, "report-search"]) $(id).value = ""; renderReportLibrary(); });
    on("report-close", "click", () => closeReport());
  }
  function renderReportLibrary() {
    renderReportLibraryFilters();
    const query = $("report-search").value.trim().toLowerCase(), source = $("report-source-filter").value;
    const status = $("report-library-status-filter").value, board = $("report-library-board-filter").value, group = $("report-library-instruction-filter").value;
    const reports = state.reports.filter((r) => (!query || `${reportName(r)} ${JSON.stringify(r)}`.toLowerCase().includes(query))
      && (!source || String(r.source || "run").toLowerCase().includes(source))
      && (!status || String(r.status || "UNKNOWN").toUpperCase() === status)
      && (!board || reportLibraryBoards(r).includes(board)) && (!group || reportLibraryGroups(r).includes(group)));
    $("report-count").textContent = `${state.reports.length} REPORT${state.reports.length === 1 ? "" : "S"}${state.reportsHaveMore ? " LOADED" : ""}`;
    $("reports-more").hidden = !state.reportsHaveMore;
    $("report-library-scope").textContent = state.reportsHaveMore ? "Search covers loaded reports. Load older reports to extend the search." : "All saved reports are loaded.";
    const header = el("thead", {}, [el("tr", {}, ["Report", "Started", "Status", "Cases", "Source"].map(label => el("th", {scope: "col", text: label})))]);
    const rows = reports.length ? reports.map(reportLibraryRow) : [el("tr", {}, [el("td", {colspan: "5", class: "empty-inline", text: "No matching reports. Complete a run or import a report CSV."})])];
    const list = $("report-list"), focusedId = document.activeElement && list.contains?.(document.activeElement) ? document.activeElement.id : "";
    list.replaceChildren(el("table", {class: "results-table report-library-table"}, [
      el("caption", {class: "visually-hidden", text: "Saved reports. Select a report name to open its details."}), header, el("tbody", {}, rows),
    ]));
    if (focusedId) document.getElementById(focusedId)?.focus({preventScroll: true});
  }
  function reportLibraryRow(report) {
    const id = identifier(report), counts = report.counts || {};
    const passed = counts.passed ?? counts.PASS ?? (Array.isArray(report.cases) ? report.cases.filter(row => String(row.status).toUpperCase() === "PASS").length : null);
    const total = counts.scheduled ?? counts.total ?? counts.cases ?? report.case_count ?? (Array.isArray(report.cases) ? report.cases.length : null);
    const stamp = recordedReportStart(report);
    const started = stamp && Number.isFinite(Date.parse(stamp)) ? el("time", {datetime: stamp, text: date(stamp)}) : el("span", {text: "Not recorded"});
    const source = String(report.source || "run").toLowerCase();
    const sourceLabel = {run: "Local run", csv: "Imported CSV", database: "Test database"}[source] || friendly(report.source || "run");
    return el("tr", {class: state.reportId === id ? "selected" : ""}, [
      el("td", {class: "report-library-name"}, [
        el("button", {id: reportNameButtonId(id), type: "button", class: "report-name-button", text: reportName(report), "aria-current": state.reportId === id ? "true" : null, onclick: () => toggleReport(id)}),
        el("span", {class: "report-library-id", text: `ID: ${id}`}),
      ]),
      el("td", {class: "report-library-started"}, [started]),
      el("td", {class: "report-library-status"}, [pill(report.status)]),
      el("td", {class: "numeric report-library-cases", "aria-label": `${text(passed)} passed / ${text(total)} total cases`, text: `${text(passed)} / ${text(total)}`}),
      el("td", {class: "report-library-source", text: sourceLabel}),
    ]);
  }
  function reportTile(report) {
    const id = identifier(report);
    const counts = report.counts || {};
    return el("button", {class: `report-tile${state.reportId === id ? " selected" : ""}`, type: "button", onclick: () => openReport(id).catch((e) => toast(e.message, "error"))}, [el("div", {class: "record-title"}, [el("strong", {text: reportName(report)}), pill(report.status)]), el("span", {class: "record-caption", text: date(report.started_at || report.created_at || report.finished_at)}), el("span", {class: "record-caption", text: `ID: ${id}`}), el("div", {class: "report-tile-meta"}, [el("span", {text: friendly(report.source || "run")}), el("span", {text: `${text(counts.passed ?? counts.PASS, "—")} passed`}), ...(report.sync_status ? [pill(report.sync_status)] : [])])]);
  }
  function recordedReportStart(report, job = state.jobs.find(row => identifier(row) === identifier(report))) {
    return report.started_at || report.display_metadata?.started_at || job?.started_at || null;
  }
  function reportName(report) {
    const job = state.jobs.find((row) => identifier(row) === identifier(report));
    const config = report.configuration || report.display_metadata || job?.request || {};
    const clean = (value) => String(value || "").replace(/[^A-Za-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
    const boards = config.boards || config.board_snapshots || [];
    const names = [...new Set(boards.map((b) => clean(b.snapshot?.model || b.snapshot?.name || b.model || b.name || b.profile_id)).filter(Boolean))];
    const groups = [...new Set((config.groups || []).map(clean).filter(Boolean))];
    const allGroups = groups.length && state.catalogId === config.catalog_id && state.groups.length === groups.length && state.groups.every((g) => groups.includes(clean(g.id)));
    const scope = allGroups ? `All_${groups.length}_Groups` : groups.length <= 4 ? groups.join("_") : `${groups.length}_Groups`;
    const stamp = recordedReportStart(report, job);
    const moment = stamp ? new Date(stamp) : null;
    const pad = (n) => String(n).padStart(2, "0");
    const time = moment && Number.isFinite(moment.getTime()) ? `${moment.getFullYear()}${pad(moment.getMonth() + 1)}${pad(moment.getDate())}_${pad(moment.getHours())}${pad(moment.getMinutes())}${pad(moment.getSeconds())}` : "";
    const parts = [names.join("_and_"), scope, time].filter(Boolean);
    return parts.length ? parts.join("_") : clean(report.name) || `Report_${clean(identifier(report)).slice(0, 8) || "Unknown"}`;
  }
  function reportNameButtonId(id) { return id ? `report-name-${encodeURIComponent(id)}` : ""; }
  function toggleReport(id) {
    if (state.reportId === id && !$("report-detail-card").hidden) { closeReport(id); return; }
    return openReport(id).catch(error => toast(error.message, "error"));
  }
  function closeReport(returnId = reportReturnId || state.reportId) {
    ++state.reportOpenGeneration;
    state.report = null; state.reportId = ""; state.casePage = 0; reportReturnId = "";
    $("report-detail-card").hidden = true;
    setExportMenu(false);
    for (const kind of ["html", "csv", "pdf"]) $(`export-${kind}`).disabled = true;
    $("export-menu-toggle").disabled = true;
    $("report-detail-title").textContent = "Report";
    $("report-detail-content").replaceChildren(); $("case-table-body").replaceChildren(); $("report-raw").textContent = "";
    renderReportLibrary();
    (document.getElementById(reportNameButtonId(returnId)) || $("report-search")).focus();
  }
  async function openReport(id) {
    reportReturnId = id;
    const generation = ++state.reportOpenGeneration;
    const data = await api(`/api/report?report_id=${encodeURIComponent(id)}`);
    if (generation !== state.reportOpenGeneration) return;
    renderReport(data.report || data, id);
    renderReportLibrary();
    $("report-detail-card").scrollIntoView({behavior: "smooth", block: "start"});
  }
  function reportCases(report) {
    if (Array.isArray(report?.cases)) return report.cases;
    const containers = report?.results || report?.reports || report?.children;
    return Array.isArray(containers) ? containers.flatMap((r) => reportCases(r)) : [];
  }
  function renderReport(report, id) {
    const changedReport = state.reportId !== id;
    reportReturnId = id || "";
    state.report = report; state.reportId = id; state.casePage = 0;
    $("report-detail-card").hidden = false;
    $("report-detail-title").textContent = reportName(report);
    setExportMenu(false);
    if (changedReport) for (const name of ["case-search", "case-board-filter", "case-instruction-filter", "case-status-filter"]) $(name).value = "";
    $("report-source-label").textContent = `${friendly(report.source || report.import_metadata?.source || "local").toUpperCase()} · ${text(report.schema_version, "schema not recorded")}`;
    const rows = reportCases(report), counts = report.counts || {};
    const count = (name) => counts[name.toLowerCase()] ?? counts[name] ?? rows.filter((r) => String(r.status).toUpperCase() === name).length;
    const total = rows.length || counts.total || counts.cases || 0;
    const metrics = el("div", {class: "report-metrics"});
    for (const [label, value, cls] of [["RETAINED CASES", total, ""], ["PASS", count("PASS") || counts.passed || 0, "pass"], ["FAIL", count("FAIL") || counts.failed || 0, "fail"], ["ERROR / TIMEOUT", Number(count("ERROR")) + Number(count("TIMEOUT")), "error"]]) metrics.append(el("div", {class: `metric ${cls}`}, [el("span", {class: "summary-label", text: label}), el("strong", {text: value})]));
    const content = $("report-detail-content"); content.replaceChildren(metrics);
    content.append(el("div", {class: "report-meta"}, [el("span", {}, [el("strong", {text: "Outcome"}), pill(report.status)]), el("span", {}, [el("strong", {text: "Started"}), date(report.started_at || report.created_at)]), el("span", {}, [el("strong", {text: "Target"}), text(report.target?.id || report.target_id || report.board)]), el("span", {}, [el("strong", {text: "Provider"}), text(report.provider || report.mode)]), el("span", {}, [el("strong", {text: "Catalog version"}), text(report.catalog_version || report.board_catalog_version || report.details?.catalog_version)]), el("span", {}, [el("strong", {text: "Elapsed"}), report.end_to_end_elapsed_s !== undefined ? `${text(report.end_to_end_elapsed_s)} s` : "Not recorded"])]));
    if (report.partial || report.import_metadata?.partial || report.restore_status === "PARTIAL") content.append(el("div", {class: "inline-notice", text: "Partial restoration: this legacy CSV did not record all run metadata. Missing information has not been reconstructed."}));
    content.append(el("p", {class: "help", text: `Report ID: ${text(report.run_id || id)}`}));
    const nativeObservations = report.provider === "native" && report.verification_scope === "native_board" && rows.some((r) => measurement(r).domain === "hardware_counter" && Number(measurement(r).sample_count) > 0 && !["NOT_RUN", "SKIP"].includes(String(r.status).toUpperCase()));
    if (nativeObservations) content.append(el("p", {class: "help", text: "Native board execution: per-case hardware-counter observations are recorded below. This run does not change public model-rule validation. Review original evidence for build, flash and identity details."}));
    else if (report.hardware_verified === false || report.mode === "demo" || report.provider === "demo") content.append(el("div", {class: "inline-notice", text: "This report does not establish real-hardware verification. Review its execution source and validation evidence."}));
    if (report.report_error) content.append(el("div", {class: "inline-notice", text: report.report_error}));
    content.append(el("p", {class: "help", text: "Timing statistics describe each individual case, target and attempt. Different cases are not pooled. Exact integer evidence is retained in exported reports."}));
    $("report-raw").textContent = json(report);
    for (const kind of ["html", "csv", "pdf"]) $(`export-${kind}`).disabled = !id;
    $("export-menu-toggle").disabled = !id;
    const unique = (getValue) => [...new Set(rows.map(getValue).filter(Boolean))].sort();
    fillSelect($("case-board-filter"), unique(caseBoard), (v) => v, (v) => v, "All boards");
    fillSelect($("case-instruction-filter"), unique(caseInstruction), (v) => v, (v) => v, "All instructions");
    renderCaseTable();
  }
  function measurement(row) { return row.measurement || row.timing || {}; }
  function caseBoard(row) { const value = row.target_id || row.board || row.target; return typeof value === "object" ? String(value?.id || value?.name || "") : String(value || ""); }
  function caseInstruction(row) { return String(row.instruction || row.operation || row.group || ""); }
  function renderCaseTable() {
    if (!state.report) return;
    const query = $("case-search").value.trim().toLowerCase(), status = $("case-status-filter").value;
    const board = $("case-board-filter").value, instruction = $("case-instruction-filter").value;
    const filterCount = [query, status, board, instruction].filter(Boolean).length;
    $("case-filter-toggle").textContent = filterCount ? `Filter (${filterCount})` : "Filter";
    $("case-failed-only").setAttribute("aria-pressed", String(status === "FAIL"));
    const rows = reportCases(state.report).filter((r) => (!status || String(r.status).toUpperCase() === status) && (!board || caseBoard(r) === board) && (!instruction || caseInstruction(r) === instruction) && (!query || JSON.stringify(r).toLowerCase().includes(query)));
    const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE)); state.casePage = Math.max(0, Math.min(state.casePage, pages - 1));
    const body = $("case-table-body"); body.replaceChildren();
    for (const row of rows.slice(state.casePage * PAGE_SIZE, (state.casePage + 1) * PAGE_SIZE)) {
      const m = measurement(row), tr = el("tr");
      const unit = m.mean_cycles !== undefined && m.mean_cycles !== null ? "cycles" : m.mean_ns !== undefined && m.mean_ns !== null ? "ns" : "";
      const mean = m.mean_cycles ?? m.mean_ns ?? m.mean ?? row.mean;
      const deviation = unit === "cycles" ? m.sample_sd_cycles : unit === "ns" ? m.sample_sd_ns ?? m.stddev_ns : m.stddev ?? m.std ?? row.std;
      const measuredText = (value) => value === undefined || value === null ? "—" : `${text(value)}${unit ? ` ${unit}` : ""}`;
      tr.append(el("td", {}, [el("span", {class: "case-primary", text: row.name || row.case_id || row.id}), el("span", {class: "case-secondary", text: row.group || row.operation || row.instruction || row.case_id || ""})]), el("td", {text: caseBoard(row)}), el("td", {}, [pill(row.status)]), el("td", {class: "numeric", text: row.expected}), el("td", {class: "numeric", text: row.actual}), el("td", {class: "numeric", text: measuredText(mean)}), el("td", {class: "numeric", text: measuredText(deviation)}), el("td", {class: "numeric", text: m.sample_count ?? m.samples ?? m.n ?? row.sample_count}));
      let expanded;
      const detail = el("button", {class: "button quiet small", type: "button", text: "Detail", "aria-expanded": "false", onclick: () => { if (expanded) { expanded.remove(); expanded = null; detail.textContent = "Detail"; detail.setAttribute("aria-expanded", "false"); } else { const cell = el("td", {colSpan: 9}, [el("pre", {text: json(row)})]); expanded = el("tr", {class: "case-expanded"}, [cell]); tr.after(expanded); detail.textContent = "Close"; detail.setAttribute("aria-expanded", "true"); } }});
      tr.append(el("td", {}, [detail])); body.append(tr);
    }
    if (!rows.length) body.append(el("tr", {}, [el("td", {colSpan: 9, text: "No matching observations. Unavailable or unexecuted tests are not passing tests."})]));
    $("case-page-label").textContent = `${rows.length.toLocaleString()} matching cases · Page ${state.casePage + 1} of ${pages}`;
    $("case-prev").disabled = state.casePage === 0; $("case-next").disabled = state.casePage >= pages - 1;
  }
  async function exportReport(format) {
    const reportId = state.reportId, name = reportName(state.report);
    const response = await fetch(`/api/report/export?report_id=${encodeURIComponent(reportId)}&format=${encodeURIComponent(format)}`, {credentials: "same-origin", cache: "no-store"});
    if (!response.ok) { const data = await response.json().catch(() => ({})); throw new Error(data.detail || `Export unavailable (${response.status})`); }
    const blob = await response.blob(), url = URL.createObjectURL(blob);
    const suffix = reportId.replace(/[^A-Za-z0-9]/g, "").slice(0, 8);
    const filename = `${name}${suffix ? `_${suffix}` : ""}.${format}`;
    const link = el("a", {href: url, download: filename}); document.body.append(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 30000);
    toast(`${format.toUpperCase()} export prepared.`, "success");
  }
  function setExportMenu(open, focusIndex = null) {
    const menu = $("export-menu"), trigger = $("export-menu-toggle");
    menu.hidden = !open; trigger.setAttribute("aria-expanded", String(open));
    if (open && focusIndex !== null) $(focusIndex ? "export-pdf" : "export-csv").focus();
  }
  function wireReportControls() {
    const refresh = () => { state.casePage = 0; renderCaseTable(); };
    on("case-search", "input", refresh);
    for (const field of ["case-board-filter", "case-instruction-filter", "case-status-filter"]) on(field, "change", refresh);
    on("case-filter-toggle", "click", () => { const panel = $("case-filter-panel"); panel.hidden = !panel.hidden; $("case-filter-toggle").setAttribute("aria-expanded", String(!panel.hidden)); });
    on("case-failed-only", "click", () => { $("case-status-filter").value = $("case-status-filter").value === "FAIL" ? "" : "FAIL"; refresh(); });
    on("case-filter-clear", "click", () => { for (const field of ["case-search", "case-board-filter", "case-instruction-filter", "case-status-filter"]) $(field).value = ""; refresh(); });
    on("case-prev", "click", () => { state.casePage--; renderCaseTable(); }); on("case-next", "click", () => { state.casePage++; renderCaseTable(); });
    on("export-menu-toggle", "click", () => { const open = $("export-menu").hidden; setExportMenu(open, open ? 0 : null); });
    on("export-menu-toggle", "keydown", (event) => { if (["ArrowDown", "ArrowUp"].includes(event.key)) { event.preventDefault(); setExportMenu(true, event.key === "ArrowUp" ? 1 : 0); } });
    for (const [index, kind] of ["csv", "pdf"].entries()) on(`export-${kind}`, "keydown", (event) => { if (["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) { event.preventDefault(); setExportMenu(true, event.key === "Home" ? 0 : event.key === "End" ? 1 : 1 - index); } });
    for (const kind of ["html", "csv", "pdf"]) on(`export-${kind}`, "click", (event) => { setExportMenu(false); if (kind !== "html") $("export-menu-toggle").focus(); action(event.currentTarget, () => exportReport(kind)); });
    document.addEventListener("pointerdown", (event) => { if (!$("export-menu-wrap").contains(event.target)) setExportMenu(false); });
    document.addEventListener("keydown", (event) => { if (!$("export-menu").hidden && ["Escape", "Tab"].includes(event.key)) { setExportMenu(false); if (event.key === "Escape") { event.preventDefault(); $("export-menu-toggle").focus(); } } });
  }
  async function importReport(file) {
    if (!file) return;
    const form = new FormData(); form.append("file", file);
    const result = await api("/api/reports/import", {method: "POST", body: form});
    await loadReports(); const report = result.report || result; const id = identifier(report);
    if (id) await openReport(id); else if (report.cases) renderReport(report, "");
    toast("CSV report imported. Review its restoration status and available fields.", "success");
  }

  function fillSelect(select, items, getId, getLabel, placeholder) {
    const previous = select.value;
    select.replaceChildren(el("option", {value: "", text: placeholder}));
    for (const item of items) select.append(el("option", {value: getId(item), text: getLabel(item)}));
    if ([...select.options].some((o) => o.value === previous)) select.value = previous;
  }
  async function loadDevices() {
    const [data, profiles] = await Promise.all([api("/api/devices"), api("/api/board-profiles")]);
    state.devices = asList(data, "devices"); state.profiles = asList(profiles, "profiles"); state.lastDeviceScan = Date.now();
    const ids = new Set(state.devices.map(boardId)); state.selectedDevices = new Set([...state.selectedDevices].filter((id) => ids.has(id)));
    const status = String(data.status || "OK").toUpperCase(), count = state.devices.length;
    const skipped = Number.isSafeInteger(data.skipped_count) && data.skipped_count > 0 ? data.skipped_count : 0;
    const ignored = skipped ? `Ignored ${skipped} non-serial interface${skipped === 1 ? "" : "s"}.` : "";
    const failed = ["DISCOVERY_ERROR", "DRIVER_UNAVAILABLE", "ERROR", "FAIL", "FAILED"].includes(status) || (status === "PARTIAL" && !count);
    const notice = $("device-notice");
    notice.hidden = false; notice.className = failed ? "field-error" : "help"; notice.setAttribute("role", failed ? "alert" : "status");
    if (failed) {
      const diagnostic = typeof data.message === "string" ? data.message : !skipped && data.limitations?.length === 1 ? data.limitations[0] : "";
      notice.textContent = [skipped ? "No usable serial devices found." : "Device discovery failed.", ignored, diagnostic || "Check the cable, driver and connection, then scan again."].filter(Boolean).join(" ");
    } else notice.textContent = [count ? `Found ${count} device${count === 1 ? "" : "s"}.` : "No serial devices found.", ignored].filter(Boolean).join(" ");
    fillSelect($("device-inspect"), state.devices, boardId, (d) => `${boardName(d)} · ${text(d.port || d.device)}`, "Choose a device");
    fillSelect($("confirm-profile"), state.profiles, (p) => p.id, (p) => `${p.name || p.model || p.id} · ${p.source || "catalog"}`, "Choose a model");
    renderDevices(); updateSelection();
  }
  function renderDevices() {
    const boardList = $("run-board-list"), overview = $("device-overview"); boardList.replaceChildren(); overview.replaceChildren();
    if (!state.devices.length) { boardList.append(empty("No devices detected. Connect a board and scan again, or use the offline console self-test.")); overview.append(empty("No enumerable devices found. Check the cable, driver and connection interface.")); }
    for (const device of state.devices) {
      const id = boardId(device), checkbox = el("input", {type: "checkbox", checked: state.selectedDevices.has(id), "aria-label": `Select ${boardName(device)} on ${text(device.port)}`});
      checkbox.addEventListener("change", () => { if (checkbox.checked) state.selectedDevices.add(id); else state.selectedDevices.delete(id); updateSelection(); });
      const recognition = device.recognition || (device.profile_id ? "USER_REGISTERED" : "UNKNOWN");
      boardList.append(el("label", {class: "board-choice"}, [checkbox, el("div", {}, [el("strong", {text: boardName(device)}), el("small", {text: `${text(device.port || device.device)} · ${text(device.description, "USB / serial interface")}`})]), pill(device.busy ? "BUSY" : recognition)]));
      const inspect = el("button", {type: "button", class: "button quiet small", text: "Inspect →", onclick: () => { $("device-inspect").value = id; renderDeviceDetails(); $("device-details").scrollIntoView({behavior: "smooth", block: "center"}); }});
      const connection = el("div", {class: "device-connection"}, [el("span", {text: `Port: ${text(device.port || device.device)}`}), el("span", {text: `Chip: ${text(device.chip || device.parameters?.chip, "Not confirmed")}`})]);
      const heading = el("div", {class: "device-heading"}, [el("h3", {text: boardName(device)}), connection]);
      overview.append(el("article", {class: "device-tile"}, [el("div", {class: "record-title"}, [heading, pill(recognition)]), el("div", {class: "device-tile-footer"}, [el("span", {text: device.identity_conflict ? "Identity conflict" : `Identity: ${text(device.identity_scope, "Unavailable")}`}), inspect])]));
    }
    renderDeviceDetails();
  }
  function renderDeviceDetails(force = false) {
    const device = state.devices.find((d) => boardId(d) === $("device-inspect").value), details = $("device-details"); details.replaceChildren();
    $("confirm-device").disabled = !device;
    if (!device) { state.inspectedDevice = ""; details.append(empty("Select a device to inspect available information.")); return; }
    const values = {Model: boardName(device), Recognition: device.recognition, Port: device.port, Description: device.description, "USB vendor / product": device.vid !== null && device.vid !== undefined ? `${Number(device.vid).toString(16).padStart(4, "0")}:${Number(device.pid).toString(16).padStart(4, "0")}` : null, "USB serial": device.serial_number, "Identity scope": device.identity_scope, "Identity ID": device.identity_id, "USB location": device.location, "Profile ID": device.profile_id};
    for (const [key, value] of Object.entries(values)) details.append(el("div", {class: "key-value"}, [el("span", {text: key}), el("span", {text: value})]));
    if (device.parameters && Object.keys(device.parameters).length) {
      details.append(el("h3", {class: "detail-subheading", text: "Parameters"}));
      for (const [key, value] of Object.entries(device.parameters)) details.append(el("div", {class: "key-value"}, [el("span", {text: friendly(key)}), el("span", {text: value})]));
    }
    if (Array.isArray(device.candidates) && device.candidates.length) {
      details.append(el("h3", {class: "detail-subheading", text: "Candidate models"}));
      const candidates = el("div", {class: "validation-list"});
      for (const candidate of device.candidates) {
        const validation = candidate.validation, status = String((validation && typeof validation === "object" ? validation.status : validation) || "UNVERIFIED").toUpperCase();
        const labels = {UNVERIFIED: "Model rule not verified", SOFTWARE_TESTED: "Model rule software tested", HARDWARE_TESTED: "Model rule hardware tested"};
        const badge = pill(labels[status] ? status : "UNKNOWN"); badge.textContent = labels[status] || "Model rule verification unavailable";
        const information = el("div", {}, [el("strong", {text: candidate.name || candidate.profile_id}), el("p", {text: `Source: ${text(candidate.source)} · Matched fields: ${text(candidate.matched_fields)}`})]);
        const scope = Array.isArray(validation?.scope) ? validation.scope.filter(value => typeof value === "string" && value.trim()) : [];
        if (scope.length) information.append(el("p", {class: "help", text: `Validation scope: ${scope.join(", ")}`}));
        candidates.append(el("div", {class: "validation-row"}, [information, badge]));
      }
      details.append(candidates);
    }
    if (force || state.inspectedDevice !== boardId(device)) {
      if (device.profile_id && state.profiles.some((p) => p.id === device.profile_id)) $("confirm-profile").value = device.profile_id;
      $("device-alias").value = device.alias || device.registration?.alias || "";
    }
    state.inspectedDevice = boardId(device);
  }
  async function confirmDevice() {
    if (!$("device-inspect").value || !$("confirm-profile").value) throw new Error("Choose both a connected device and a model profile.");
    const result = await api("/api/devices/confirm", {method: "POST", body: {device_id: $("device-inspect").value, profile_id: $("confirm-profile").value, alias: $("device-alias").value.trim()}});
    toast(result.persisted === false ? "Applied for this session only: the interface does not provide a stable identity." : "Physical device registration saved. The general model rule remains independently validated.", result.persisted === false ? "info" : "success");
    await loadDevices();
  }
  function jsonObject(id, label) {
    let value; try { value = JSON.parse($(id).value || "{}"); } catch (_) { throw new Error(`${label} must be valid JSON.`); }
    if (!value || Array.isArray(value) || typeof value !== "object") throw new Error(`${label} must be a JSON object.`);
    return value;
  }
  async function saveModel() {
    const name = $("model-name").value.trim(); if (!name) throw new Error("Enter a model name.");
    const parameters = jsonObject("model-specs", "Specifications"), match = jsonObject("model-match", "Matching features");
    if ($("model-revision").value.trim()) parameters.hardware_revision = $("model-revision").value.trim();
    const id = `user-${name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 55) || "model"}-${Date.now().toString(36)}`;
    await api("/api/board-profiles", {method: "POST", body: {id, name, model: name, manufacturer: $("model-manufacturer").value.trim(), chip: $("model-chip").value.trim(), parameters, match, identity_scope: "usb_interface"}});
    toast("Local model profile saved as unverified.", "success"); await loadDevices(); $("confirm-profile").value = id;
  }
  async function checkCatalog(silent = false) {
    try {
      const data = await api("/api/catalog/update");
      const available = data.update_available || data.available;
      state.downloadedCatalog = available ? {use_downloaded: true, expected_version: data.current_version} : null;
      $("apply-catalog").disabled = !state.catalogFile && !state.downloadedCatalog;
      $("catalog-update-pill").replaceWith(Object.assign(pill(available ? "UPDATE AVAILABLE" : data.status || "CHECKED"), {id: "catalog-update-pill"}));
      $("catalog-update-summary").textContent = data.message || data.reason || (available ? "A new catalog version is available. Apply it explicitly after reviewing the update." : `Current catalog: ${text(data.current_version || data.catalog_version || data.version)}.`);
      $("catalog-update-result").hidden = false; $("catalog-update-result").textContent = json(data);
      if (available) toast("A public board catalog update is available. It has not been applied.");
    } catch (error) { if (!silent) throw error; $("catalog-update-summary").textContent = `Update check unavailable: ${error.message}`; }
  }
  async function applyCatalog() {
    const candidate = state.catalogFile || state.downloadedCatalog;
    if (!candidate) throw new Error("Check for an update or select a catalog JSON file first.");
    const result = await api("/api/catalog/update", {method: "POST", body: candidate});
    $("catalog-update-result").hidden = false; $("catalog-update-result").textContent = json(result);
    toast("Catalog application completed. Check the returned version and validation status.", "success"); await loadDevices(); await checkCatalog(true);
  }

  async function loadAssets() {
    state.assets = asList(await api("/api/assets"), "assets");
    const name = (a) => a.name || a.filename || a.original_filename || identifier(a);
    fillSelect($("asset-inspect"), state.assets, identifier, name, "Choose an asset");
    fillSelect($("run-asset"), state.assets, identifier, name, "Choose an uploaded asset");
    const list = $("asset-list"); list.replaceChildren();
    if (!state.assets.length) list.append(empty("No uploaded assets yet."));
    for (const asset of state.assets) list.append(el("button", {class: "record-button", type: "button", onclick: () => { $("asset-inspect").value = identifier(asset); renderAsset(); }}, [el("div", {class: "record-title"}, [el("strong", {text: name(asset)}), pill(asset.status || asset.validation_status || "UNVERIFIED")]), el("span", {class: "record-caption", text: `${text(asset.kind || asset.type, "Test asset")} · ${identifier(asset).slice(0, 18)}`})]));
    renderAsset(); updateSelection();
  }
  function renderValidation(value, container) {
    container.replaceChildren();
    let stages = value.stages || value.validation?.stages || value.layers || value.validation?.layers || value.checks;
    if (stages && !Array.isArray(stages) && typeof stages === "object") stages = Object.entries(stages).map(([name, item]) => typeof item === "object" ? {name, ...item} : {name, status: item});
    if (Array.isArray(stages)) {
      const list = el("div", {class: "validation-list"});
      for (const stage of stages) list.append(el("div", {class: "validation-row"}, [el("div", {}, [el("strong", {text: friendly(stage.name || stage.layer || stage.stage || stage.id)}), el("p", {text: stage.message || stage.reason || stage.error || stage.detail || ""})]), pill(stage.status || stage.result || "NOT_RUN")]));
      container.append(list);
    }
    container.append(el("details", {class: "raw-details", open: !stages}, [el("summary", {text: "Asset metadata and validation evidence"}), el("pre", {text: json(value)})]));
  }
  function renderAsset() {
    const asset = state.assets.find((a) => identifier(a) === $("asset-inspect").value);
    const hardwareAsset = asset?.manifest?.target?.backend === "esp-idf-serial";
    $("validate-asset-static").disabled = !asset; $("validate-asset-execute").disabled = !asset || hardwareAsset;
    $("validate-asset-execute").textContent = hardwareAsset ? "Host execution only" : "Run executable validation";
    $("asset-validation-help").textContent = hardwareAsset ? "Validation does not flash devices. Use Run tests → Uploaded test asset with a selected board to explicitly build, flash and execute this program." : "Executable validation starts uploaded code in a worker. A compile or offline pass is not a hardware pass.";
    if (!asset) { $("asset-validation-result").replaceChildren(empty("Select an asset to inspect its validation evidence.")); return; }
    renderValidation(asset, $("asset-validation-result"));
  }
  async function uploadAssets() {
    const files = [...$("asset-files").files]; if (!files.length) throw new Error("Choose at least one file.");
    const form = new FormData();
    for (const file of files) form.append(files.length === 1 ? "file" : "files", file);
    await api("/api/assets/upload", {method: "POST", body: form});
    $("asset-files").value = ""; $("asset-upload-preview").replaceChildren(); $("upload-assets").disabled = true;
    await loadAssets(); toast(`${files.length} asset${files.length === 1 ? "" : "s"} uploaded. No uploaded code has been executed.`, "success");
  }
  async function validateAsset(execute) {
    const id = $("asset-inspect").value; if (!id) throw new Error("Choose an uploaded asset first.");
    const asset = state.assets.find((item) => identifier(item) === id);
    const declared = asset?.manifest?.target;
    const boards = selectedBoards();
    const target = declared?.backend === "esp-idf-serial" && boards.length ? {...declared, ...boards[0]} : null;
    const result = await api(`/api/assets/${encodeURIComponent(id)}/validate`, {method: "POST", body: {execute, target}});
    renderValidation(result.validation || result, $("asset-validation-result"));
    if (result.job || result.kind) { state.selectedJob = identifier(result.job || result); await loadJobs(); }
    toast(execute ? "Executable validation returned. Review each stage and target scope." : "Static validation returned. Hardware execution is still a separate check.");
  }
  function dependencyEntry(profile) {
    if (!state.dependencyProfiles.has(profile)) state.dependencyProfiles.set(profile, {profile, jobId: "", action: "", job: null, generation: 0, submitting: false, loading: false, after: 0, events: [], logs: {}, error: "", loaded: false});
    return state.dependencyProfiles.get(profile);
  }
  function bindDependencyJob(profile, job, actionName) {
    const previous = dependencyEntry(profile);
    if (previous.jobId === identifier(job)) { previous.job = {...previous.job, ...job}; return previous; }
    const entry = {profile, jobId: identifier(job), action: actionName || job.request?.action || "check", job, generation: previous.generation + 1, submitting: false, loading: false, after: 0, events: [], logs: {}, error: "", loaded: false};
    state.dependencyProfiles.set(profile, entry);
    return entry;
  }
  function discoverDependencyJobs() {
    const seen = new Set();
    for (const job of state.jobs) {
      const profile = job.request?.profile;
      if (job.kind !== "maintenance" || !profile || seen.has(profile)) continue;
      seen.add(profile);
      const entry = dependencyEntry(profile);
      if (entry.submitting) continue;
      if (!entry.jobId || entry.jobId === identifier(job) || (job.created_at && job.created_at > (entry.job?.created_at || ""))) bindDependencyJob(profile, job);
    }
    renderDependencies();
  }
  function dependencyViewEntry(profile) {
    const individual = dependencyEntry(profile), parent = state.dependencyProfiles.get("all");
    if (profile === "all" || !parent?.jobId || individual.submitting) return individual;
    const timestamp = entry => Date.parse(entry.job?.created_at || entry.job?.started_at || "");
    const individualTime = timestamp(individual), parentTime = timestamp(parent);
    if (individual.jobId && Number.isFinite(individualTime) && Number.isFinite(parentTime) && individualTime > parentTime) return individual;
    // A newer durable batch invalidates old permissions even before its detail arrives.
    const row = parent.job?.maintenance_result?.results?.find(item => item?.profile === profile);
    parent.profileViews ||= new Map();
    if (!parent.profileViews.has(profile)) parent.profileViews.set(profile, {profile});
    const view = parent.profileViews.get(profile);
    Object.assign(view, {jobId: parent.jobId, action: parent.action, job: {...parent.job, maintenance_result: row || null},
      generation: parent.generation, submitting: parent.submitting, loading: parent.loading, loaded: parent.loaded,
      events: parent.events, logs: parent.logs, error: parent.error, sourceProfile: "all"});
    return view;
  }
  function dependencyReadiness(entry) {
    const result = entry.job?.maintenance_result;
    if (!result) return null;
    if (result.readiness && typeof result.readiness === "object") return result.readiness;
    if (entry.profile === "all" && Array.isArray(result.results) || entry.action === "check" || ["READY", "NOT_READY", "UNSUPPORTED"].includes(result.status) || result.checks) return result;
    return null;
  }
  let dependencyClearPending = null;
  function dependencyClearSnapshot(profile) {
    const entry = dependencyViewEntry(profile), readiness = dependencyReadiness(entry);
    const status = String(entry.job?.status).toUpperCase();
    const completedRow = entry.sourceProfile === "all" && ["COMPLETED", "SKIPPED"].includes(readiness?.operation?.status);
    const terminal = entry.sourceProfile === "all" ? completedRow && [...COMPLETE, "BLOCKED", "ERROR", "FAILED", "CANCELLED", "CANCELED", "TIMEOUT"].includes(status)
      : COMPLETE.has(status) || status === "BLOCKED" && readiness?.status === "NOT_READY";
    const busy = [...state.dependencyProfiles.values()].some(item => item.submitting || ACTIVE.has(String(item.job?.status).toUpperCase()) || item.job?.reconciliation_required) || state.jobs.some(job => ACTIVE.has(String(job.status).toUpperCase()) || job.reconciliation_required);
    if (!["core", "native"].includes(profile) || busy || !terminal || !entry.loaded || entry.loading || entry.error || !entry.jobId || readiness?.profile !== profile || !["READY", "NOT_READY"].includes(readiness?.status) || readiness?.owned !== true || readiness?.can_clear !== true || typeof readiness.clear_target !== "string" || !readiness.clear_target.trim()) return null;
    return {profile, entry, jobId: entry.jobId, generation: entry.generation, fingerprint: JSON.stringify(readiness), target: readiness.clear_target};
  }
  function dependencyClearMatches(snapshot) {
    if (!snapshot || snapshot.consumed || ($("dependency-profile").value || "core") !== snapshot.profile) return false;
    const current = dependencyClearSnapshot(snapshot.profile);
    return Boolean(current && current.entry === snapshot.entry && current.jobId === snapshot.jobId && current.generation === snapshot.generation && current.fingerprint === snapshot.fingerprint && current.target === snapshot.target);
  }
  function closeDependencyClear(restoreFocus = true) {
    dependencyClearPending = null;
    const dialog = $("dependency-clear-dialog");
    if (dialog?.open) dialog.close();
    if (restoreFocus) ($("dependency-clear").disabled ? $("dependency-profile") : $("dependency-clear")).focus();
  }
  function rejectDependencyClear() {
    closeDependencyClear();
    toast("The profile, readiness or active jobs changed, or the exact owned target is not recorded. Check readiness again before clearing installed dependencies.", "error");
  }
  function requestDependencyClear() {
    if (dependencyClearPending && $("dependency-clear-dialog").open) return;
    const profile = $("dependency-profile").value || "core", snapshot = dependencyClearSnapshot(profile);
    if (!snapshot) { rejectDependencyClear(); return; }
    dependencyClearPending = snapshot;
    $("dependency-clear-description").textContent = `Permanently delete the exclusively owned installed environment for profile ${profile}? This removes its installed dependencies and files. Reinstallation will be needed to use this profile again.`;
    $("dependency-clear-target").textContent = snapshot.target;
    $("dependency-clear-dialog").showModal();
    $("dependency-clear-cancel").focus();
  }
  async function confirmDependencyClear() {
    const approved = dependencyClearPending;
    if (!approved) return;
    await submitDependencyMaintenance("clear", approved.profile, approved);
  }
  function dependencyCheckSummary(check) {
    const argv = Array.isArray(check.argv) ? check.argv : Array.isArray(check.command) ? check.command : [];
    const commands = argv.filter(value => typeof value === "string").map(value => value.replace(/^.*[\\/]/, "").replace(/\.exe$/i, ""));
    const scriptIndex = argv.indexOf("-c"), script = scriptIndex >= 0 ? String(argv[scriptIndex + 1] || "") : "";
    const output = String(check.stdout || check.output || "").trim();
    const version = output.match(/\bv?(\d+\.\d+(?:\.\d+)*)/i)?.[1];
    const required = typeof check.expected_version === "string" || typeof check.expected_version === "number" ? `Required: ${check.expected_version}` : "";
    const versionLines = () => [version ? `Installed: ${version}` : "Version unavailable.", required].filter(Boolean);
    const object = value => value && typeof value === "object" && !Array.isArray(value);
    const parsed = () => { try { return JSON.parse(output); } catch (_) { return null; } };
    if (object(check.versions) || /importlib\.metadata/.test(script)) {
      const versions = object(check.versions) ? check.versions : parsed();
      const entries = object(versions) ? Object.entries(versions).filter(([, value]) => typeof value === "string" || typeof value === "number") : [];
      return {name: "Python packages", lines: entries.length ? entries.map(([name, value]) => `${name}: ${value}`) : ["Package versions unavailable. See technical details."]};
    }
    if (/platform\.python_version|sys\.version/.test(script) || argv.length === 2 && /^python(?:\d+(?:\.\d+)*)?$/i.test(commands[0]) && ["--version", "-V"].includes(argv[1])) return {name: "Python version", lines: versionLines()};
    if (/serial\.VERSION/.test(script) && /reportlab\.Version/.test(script)) {
      const values = output.split(/\s+/);
      return {name: "Python packages", lines: values.length === 2 && values.every(value => /^\d+(?:\.\d+)+$/.test(value)) ? [`pyserial: ${values[0]}`, `reportlab: ${values[1]}`] : ["Package versions unavailable. See technical details."]};
    }
    if (check.code === "SDK_PYTHON_PROBE") {
      const identity = parsed();
      const lines = object(identity) ? [["Interpreter", identity.executable], ["Environment", identity.prefix]].filter(([, value]) => typeof value === "string" && value).map(([label, value]) => `${label}: ${value}`) : [];
      return {name: "SDK Python environment", lines: lines.length ? lines : ["Interpreter identity unavailable. See technical details."]};
    }
    if (check.code === "SDK_VERSION" || commands.includes("idf.py")) return {name: "ESP-IDF version", lines: versionLines()};
    if (check.code === "SDK_TOOLS_CHECK" || commands.includes("idf_tools.py") && argv.includes("check")) return {name: "ESP-IDF tools", lines: [check.ok ? "Required SDK tools are available." : "Required SDK tools are not ready. See technical details."]};
    const container = ["docker", "podman"].includes(commands[0]);
    if (container && argv[1] === "info") return {name: "Linux container engine", lines: [check.ok && output === "linux" ? "Linux engine available." : output === "windows" ? "Linux engine required; current mode: Windows." : "Linux engine unavailable. See technical details."]};
    if (container && argv[1] === "run") return {name: "Upstream toolchain", lines: [check.ok ? "Container tool check passed." : "Container tool check did not pass. See technical details."]};
    if (output === "No installed upstream image is recorded") return {name: "Upstream image", lines: ["No upstream image is recorded."]};
    const tools = {esptool: "esptool", cmake: "CMake", ninja: "Ninja", "riscv32-esp-elf-gcc": "RISC-V compiler", "riscv64-unknown-elf-gcc": "RISC-V compiler", sail_riscv_sim: "Sail simulator", uv: "uv", ruby: "Ruby", bundle: "Bundler", mise: "mise"};
    const tool = Object.keys(tools).find(name => commands.includes(name));
    if (check.code === "TOOL_LAYOUT") return {name: `${text(tools[check.tool] || check.tool, "SDK tool")} installation`, lines: [Array.isArray(check.installed_versions) && check.installed_versions.length ? `Installed versions: ${check.installed_versions.join(", ")}` : "No installed versions recorded.", required, check.readiness_verified === false ? "Readiness requires SDK export/check." : ""].filter(Boolean)};
    if (tool) return {name: `${tools[tool]} version`, lines: versionLines()};
    const errors = {MISSING_SDK: "ESP-IDF SDK", MISSING_TOOLS: "ESP-IDF tools", MISSING_SDK_PYTHON: "SDK Python environment", SDK_PYTHON_MISMATCH: "SDK Python environment", SDK_PROBE_FAILURE: "ESP-IDF environment", TOOLS_LAYOUT_CONFLICT: "ESP-IDF tool layout", SDK_VERSION_MISMATCH: "ESP-IDF version", TOOL_VERSION_MISMATCH: "SDK tool version"};
    return {name: errors[check.code] || "Environment check", lines: [check.ok ? "Check passed." : "Check did not pass. See technical details."]};
  }
  function renderAggregateDependencies(result) {
    const list = el("div", {class: "validation-list dependency-profile-results", "aria-label": "Dependency profile results"});
    for (const profile of ["core", "native", "upstream", "ui"]) {
      const row = result.results.find(item => item?.profile === profile), operation = row?.operation || {};
      const copy = [el("div", {class: "record-title"}, [el("strong", {text: dependencyProfileLabel(profile)}), pill(row?.status || "UNKNOWN")]),
        el("div", {class: "dependency-status-row"}, [el("span", {text: "Action"}), el("span", {text: ACTIONS[operation.action]?.label || "No recorded action"}), pill(operation.status || "NOT_RUN")])];
      const failed = row?.status !== "READY" && Array.isArray(row?.checks) ? [...new Set(row.checks.filter(check => check?.ok === false).map(check => dependencyCheckSummary(check).name))] : [];
      if (failed.length) copy.push(el("p", {class: "help", text: `Not ready: ${failed.join("; ")}.`}));
      for (const reason of new Set([operation.reason, row?.reason].filter(value => typeof value === "string" && value))) {
        const policy = profile === "upstream" && reason === row?.reason && /^Shared container engines and images are never claimed/.test(reason);
        copy.push(el("p", {class: "help", text: policy ? `Policy: ${reason}` : reason}));
      }
      if (!row) copy.push(el("p", {class: "help", text: "No recorded result for this profile."}));
      if (Array.isArray(row?.missing) && row.missing.length) copy.push(el("p", {class: "help", text: `Missing dependencies: ${row.missing.map(value => text(value)).join(", ")}`}));
      list.append(el("article", {class: "validation-row dependency-profile-result", "data-dependency-profile": profile}, copy));
    }
    return list;
  }
  function renderDependencies() {
    const profile = $("dependency-profile").value || "core";
    if (dependencyClearPending && !dependencyClearMatches(dependencyClearPending)) rejectDependencyClear();
    const entry = dependencyViewEntry(profile), result = entry.job?.maintenance_result, readiness = dependencyReadiness(entry);
    const busy = entry.submitting || (entry.job && ACTIVE.has(String(entry.job.status).toUpperCase()));
    const tracked = [...state.dependencyProfiles.values()];
    const frameworkBusy = tracked.some(item => item.submitting || ACTIVE.has(String(item.job?.status).toUpperCase())) || state.jobs.some(job => ACTIVE.has(String(job.status).toUpperCase()) || job.reconciliation_required);
    const changing = tracked.some(item => (item.submitting && item.pendingAction !== "check") || (item.action !== "check" && ACTIVE.has(String(item.job?.status).toUpperCase()))) || state.jobs.some(job => job.kind === "maintenance" && job.request?.action !== "check" && (ACTIVE.has(String(job.status).toUpperCase()) || job.reconciliation_required));
    const unavailableAll = profile === "all" && state.features.all_dependencies !== true;
    $("dependency-check").disabled = Boolean(busy || changing || unavailableAll);
    $("dependency-install").disabled = Boolean(busy || frameworkBusy || unavailableAll || profile === "ui" || readiness?.can_install !== true);
    $("dependency-clear").disabled = !dependencyClearSnapshot(profile);
    $("dependency-all-help").hidden = profile !== "all";
    $("dependency-all-help").textContent = "Select an individual profile to clear installed dependencies. All installs only eligible missing framework-managed dependencies.";
    const content = $("dependency-result");
    if (!entry.jobId) {
      content.replaceChildren(empty(entry.submitting ? "Submitting dependency operation…" : "No recorded operation for this profile. Check readiness to inspect its environment and available actions."));
      if (entry.error) content.append(el("p", {class: "field-error", role: "alert", text: entry.error}));
      if (profile === "ui") content.append(el("p", {class: "help", text: "The running console environment is maintained by the root launcher. Install and clear are unavailable here."}));
      return;
    }
    // Preserve disclosure state, scroll position and focused log while new evidence arrives.
    const disclosure = {};
    const checkSources = Array.isArray(readiness?.checks) ? readiness.checks.map((_, index) => `check-${index}`) : [];
    for (const source of ["diagnostics", "worker", "events", "metadata", ...checkSources]) {
      const panel = $(`dependency-${source}`), output = $(`dependency-${source}-output`);
      disclosure[source] = {open: panel?.open, scroll: output?.scrollTop || 0, focus: document.activeElement === output, summaryFocus: document.activeElement === panel?.children[0], jobId: panel?.getAttribute("data-job-id")};
    }
    content.replaceChildren(el("div", {class: "job-meta"}, [el("strong", {text: `${ACTIONS[entry.action]?.label || "Dependency operation"} · ${dependencyProfileLabel(profile)}`})]), el("div", {class: "dependency-status-row"}, [el("span", {text: "Task status"}), pill(entry.job?.status || "QUEUED"), el("span", {text: "Environment readiness"}), pill(readiness?.status || "UNKNOWN")]));
    if (entry.sourceProfile === "all") content.append(el("p", {class: "help", text: "Evidence source: All dependencies. Logs and task status belong to the same parent operation."}));
    if (busy) content.append(progressNode(entry.job?.progress, entry.job?.status || "QUEUED", friendly(entry.job?.phase || "Waiting for worker")));
    if (entry.error) content.append(el("p", {class: "field-error", role: "alert", text: `Evidence refresh failed: ${entry.error}. Recorded evidence is retained; reconnect to resume.`}));
    if (entry.job?.error) content.append(el("div", {class: "inline-notice", text: typeof entry.job.error === "string" ? entry.job.error : json(entry.job.error)}));
    if (result) {
      if (result.status && result.status !== readiness?.status) content.append(el("p", {class: "help", text: `Operation outcome: ${friendly(result.status)}`}));
      if (result.reason) content.append(el("p", {class: "help", text: result.reason}));
      if (readiness?.reason && readiness.reason !== result.reason) content.append(el("p", {class: "help", text: readiness.reason}));
      if (!readiness) content.append(el("p", {class: "help", text: "Current readiness has not been checked after this operation. Check readiness before another install or clear."}));
      if (result.operation) content.append(el("div", {class: "dependency-status-row"}, [el("span", {text: "Profile action"}), el("span", {text: ACTIONS[result.operation.action]?.label || "Dependency operation"}), pill(result.operation.status || "UNKNOWN"), ...(result.operation.reason ? [el("span", {text: result.operation.reason})] : [])]));
      if (profile === "all" && Array.isArray(result.results)) content.append(renderAggregateDependencies(result));
      if (profile !== "all") {
      const facts = {...result, ...readiness};
      const list = el("div", {class: "key-value-list dependency-facts"});
      for (const [key, label] of [["missing", "Missing dependencies"], ["owned", "Exclusive ownership"], ["ownership", "Ownership"], ["path", "Environment path"], ["paths", "Environment paths"], ["can_install", "Install permitted"], ["can_clear", "Clear permitted"], ["removed", "Removed paths"], ["preserved", "Preserved items"]]) {
        const value = facts[key];
        if (value === undefined) continue;
        const boolean = typeof value === "boolean", unverified = value === null || ["owned", "can_install", "can_clear"].includes(key) && !boolean;
        const badge = boolean || unverified;
        const content = el("span", {class: `dependency-fact-value${badge ? ` pill ${value === true ? "success" : "subtle"}` : ""}`, text: unverified ? "Unverified" : boolean ? value ? "Yes" : "No" : Array.isArray(value) ? value.join(", ") || "None" : text(value)});
        list.append(el("div", {class: `dependency-fact${badge ? "" : " dependency-fact-text"}`}, [el("span", {class: "dependency-fact-label", text: label}), content]));
      }
      content.append(list);
      if (Array.isArray(readiness?.checks)) {
        const checks = el("div", {class: "validation-list"}), restore = [];
        for (const [index, check] of readiness.checks.entries()) {
          const summary = dependencyCheckSummary(check), saved = disclosure[`check-${index}`];
          const previous = saved.jobId === entry.jobId ? saved : {};
          const output = el("pre", {id: `dependency-check-${index}-output`, class: "compact-pre", tabindex: "0", text: json(check)});
          const panel = el("details", {id: `dependency-check-${index}`, class: "raw-details", "data-job-id": entry.jobId, open: previous.open}, [el("summary", {text: "Technical details"}), output]);
          checks.append(el("div", {class: "validation-row"}, [el("div", {}, [el("strong", {text: summary.name}), ...summary.lines.map(line => el("p", {text: line})), panel]), pill(check.ok ? "PASS" : "NOT_READY")]));
          restore.push({output, panel, previous});
        }
        content.append(checks);
        for (const {output, panel, previous} of restore) {
          output.scrollTop = previous.scroll || 0;
          if (previous.focus) output.focus({preventScroll: true});
          else if (previous.summaryFocus) panel.children[0].focus({preventScroll: true});
        }
      }
      }
    } else content.append(el("p", {class: "help", text: "Waiting for the worker to record its dependency result. Task completion and environment readiness are separate."}));
    if (frameworkBusy && !busy) content.append(el("p", {class: "help", text: "Dependency changes require an idle framework. Wait for active jobs or unresolved worker reconciliation to finish."}));
    for (const source of ["diagnostics", "worker", "events", "metadata"]) {
      const log = entry.logs[source];
      const label = {diagnostics: "Full dependency diagnostics", worker: "Worker stdout and stderr", events: "Persisted task events", metadata: "Dependency result metadata"}[source];
      const value = source === "events" ? entry.events.map(eventText).join("\n") || "No events recorded yet." : source === "metadata" ? json({job_id: entry.jobId, result: result || {}}) : log?.text || (log?.resetting ? "Log changed; reading again from the beginning." : log?.available === false ? "No log file is available for this operation." : "No output recorded yet.");
      const output = el("pre", {id: `dependency-${source}-output`, class: "log-output", tabindex: "0", text: value});
      const panel = el("details", {id: `dependency-${source}`, class: "raw-details", open: disclosure[source].open}, [el("summary", {text: `${label}${log?.hasMore ? " · more output loading" : ""}`}), output]);
      content.append(panel); output.scrollTop = disclosure[source].scroll;
      if (disclosure[source].focus) output.focus({preventScroll: true});
      else if (disclosure[source].summaryFocus) panel.children[0].focus({preventScroll: true});
    }
  }
  async function loadDependencyDetail(profile) {
    const entry = dependencyEntry(profile);
    if (!entry.jobId || entry.loading || entry.loaded) return;
    const id = entry.jobId, generation = ++entry.generation;
    entry.loading = true;
    try {
      const urls = [`/api/jobs/${encodeURIComponent(id)}?include_result=false`, `/api/jobs/${encodeURIComponent(id)}/events?after=${entry.after}`, ...["diagnostics", "worker"].map(source => `/api/jobs/${encodeURIComponent(id)}/log?source=${source}&after=${entry.logs[source]?.after || 0}&limit=16384`)];
      const [jobData, eventData, diagnostics, worker] = await Promise.all(urls.map(url => api(url)));
      if (state.dependencyProfiles.get(profile) !== entry || entry.generation !== generation || entry.jobId !== id) return;
      entry.job = jobData.job || jobData;
      const rows = asList(eventData, "events");
      for (const event of rows) if (Number(event.sequence) > entry.after) { entry.events.push(event); entry.after = Number(event.sequence); }
      entry.events = entry.events.slice(-500);
      for (const [source, data] of [["diagnostics", diagnostics], ["worker", worker]]) {
        const previous = entry.logs[source] || {text: "", after: 0};
        entry.logs[source] = {text: (data.reset ? "" : previous.text) + text(data.text, ""), after: data.reset ? 0 : data.next_after ?? previous.after, available: data.available, hasMore: Boolean(data.reset || data.has_more), resetting: Boolean(data.reset)};
      }
      entry.loaded = !ACTIVE.has(String(entry.job.status).toUpperCase()) && rows.length < 500 && !entry.logs.diagnostics.hasMore && !entry.logs.worker.hasMore;
      entry.error = "";
    } catch (error) { if (state.dependencyProfiles.get(profile) === entry && entry.generation === generation) entry.error = error.message || String(error); }
    finally {
      entry.loading = false;
      if (state.dependencyProfiles.get(profile) === entry) renderDependencies();
    }
  }
  async function refreshDependencyDetails() {
    await Promise.all([...state.dependencyProfiles.keys()].map(loadDependencyDetail));
  }
  async function maintenance(actionName) {
    if (!ACTIONS[actionName]) throw new Error("Unknown dependency action.");
    const profile = $("dependency-profile").value || "core";
    if (profile === "all") {
      if (state.features.all_dependencies !== true) { toast("All dependencies is unavailable on this service. Select an individual profile.", "error"); return; }
      if (actionName === "clear") { toast("Select an individual profile to clear installed dependencies.", "error"); return; }
      if (actionName === "install" && dependencyReadiness(dependencyViewEntry(profile))?.can_install !== true) { toast("Check All dependencies for eligible missing dependencies before installing.", "error"); return; }
    }
    if (actionName === "clear") return requestDependencyClear();
    return submitDependencyMaintenance(actionName, profile);
  }
  async function submitDependencyMaintenance(actionName, profile, approved = null) {
    if (profile === "all" && (state.features.all_dependencies !== true || actionName === "clear")) return;
    if (actionName === "clear") {
      if (!approved || approved !== dependencyClearPending) return;
      if (!dependencyClearMatches(approved)) { rejectDependencyClear(); return; }
      approved.consumed = true;
      closeDependencyClear(false);
    }
    const pending = dependencyEntry(profile);
    if (pending.submitting || (pending.job && ACTIVE.has(String(pending.job.status).toUpperCase()))) return;
    pending.submitting = true; pending.pendingAction = actionName; pending.error = ""; renderDependencies();
    try {
      const result = await api(`/api/dependencies/${actionName}`, {method: "POST", body: {profile}});
      if (state.dependencyProfiles.get(profile) !== pending) return;
      const job = result.job || result;
      if (!identifier(job)) throw new Error("The service did not return a dependency job ID.");
      bindDependencyJob(profile, job, actionName); renderDependencies();
      await loadJobs();
    } catch (error) { dependencyEntry(profile).error = error.message || String(error); throw error; }
    finally { pending.submitting = false; pending.pendingAction = ""; renderDependencies(); }
  }

  function databaseFields() {
    const kind = $("db-type").value; $("sqlite-fields").hidden = kind !== "sqlite"; $("remote-db-fields").hidden = kind === "sqlite"; $("mssql-fields").hidden = kind !== "mssql";
  }
  function connectionBody() {
    const type = $("db-type").value;
    const data = {type, name: $("db-name").value.trim() || "Test history", remember_password: $("db-remember").checked};
    if ($("saved-connection").value) data.id = $("saved-connection").value;
    if (type === "sqlite") data.file_path = $("db-path").value.trim();
    else {
      data.host = $("db-host").value.trim(); data.port = Number($("db-port").value); data.database = $("db-database").value.trim(); data.username = $("db-username").value.trim();
      if ($("db-password").value) data.password = $("db-password").value;
      if (type === "mssql") { data.driver = $("db-driver").value.trim() || "ODBC Driver 18 for SQL Server"; data.encrypt = true; data.trust_server_certificate = false; }
    }
    return data;
  }
  async function loadConnections() {
    const data = await api("/api/database/connections"); state.connections = asList(data, "connections");
    fillSelect($("saved-connection"), state.connections, identifier, (c) => `${c.name || c.id} · ${String(c.type).toUpperCase()}${c.active ? " · active" : ""}`, "New connection");
    const active = state.connections.find((c) => c.active);
    const status = data.sync_status || (data.status?.pending ? "PENDING SYNC" : active ? "CONNECTED" : "NOT CONNECTED");
    $("sync-status").replaceWith(Object.assign(pill(status), {id: "sync-status"}));
    if (data.status && typeof data.status === "object") operationResult("sync-result", data.status);
  }
  function selectConnection() {
    const connection = state.connections.find((c) => identifier(c) === $("saved-connection").value);
    $("db-password").value = "";
    if (!connection) { $("database-form").reset(); databaseFields(); return; }
    $("db-name").value = connection.name || ""; $("db-type").value = connection.type || "sqlite"; $("db-path").value = connection.file_path || connection.path || "";
    $("db-host").value = connection.host || ""; $("db-port").value = connection.port || (connection.type === "mssql" ? 1433 : 3306); $("db-database").value = connection.database || ""; $("db-username").value = connection.username || ""; $("db-driver").value = connection.driver || "";
    $("db-password").placeholder = connection.credential_saved ? "A password is stored in the system vault" : "Not stored in a configuration file";
    $("db-remember").checked = connection.remember_password !== false; databaseFields();
  }
  function operationResult(id, data) {
    const container = $(id); container.replaceChildren();
    if (data.status || data.connected !== undefined) container.append(pill(data.status || (data.connected ? "CONNECTED" : "DISCONNECTED")));
    if (data.message || data.reason) container.append(el("p", {class: "help", text: data.message || data.reason}));
    container.append(el("pre", {text: json(data)}));
  }
  async function testDatabase() { const data = await api("/api/database/test", {method: "POST", body: connectionBody()}); operationResult("database-result", data); }
  async function connectDatabase() {
    const data = await api("/api/database/connect", {method: "POST", body: connectionBody()});
    $("db-password").value = ""; operationResult("database-result", data); await loadConnections();
    toast("Connection operation returned. Review connectivity, permissions and credential-storage status.");
  }
  async function syncDatabase() {
    const id = $("saved-connection").value || state.connections.find((c) => c.active)?.id;
    const data = await api("/api/database/sync", {method: "POST", body: id ? {connection_id: id} : {}});
    operationResult("sync-result", data); await loadConnections(); await loadReports();
  }
  async function databaseHistory(append = false) {
    const id = $("saved-connection").value || state.connections.find((c) => c.active)?.id;
    const generation = ++state.databaseHistoryGeneration;
    const continuing = append && state.databaseHistoryId === (id || "");
    const offset = continuing ? state.databaseHistoryNext : 0;
    const parameters = new URLSearchParams({limit: "200", offset: String(offset)});
    if (id) parameters.set("connection_id", id);
    const data = await api(`/api/database/history?${parameters}`);
    if (generation !== state.databaseHistoryGeneration) return;
    const page = Array.isArray(data) ? data : data.reports || data.history || data.records || [];
    const reports = continuing ? [...state.databaseReports, ...page] : page;
    state.databaseReports = reports; state.databaseHistoryId = id || "";
    state.databaseHistoryNext = data.next_offset ?? reports.length;
    $("database-history-more").hidden = !data.has_more;
    $("database-history-card").hidden = false;
    const list = $("database-history-list"); list.replaceChildren();
    if (!reports.length) list.append(empty(data.message || "No test history returned by this connection."));
    for (const entry of reports) {
      const report = entry.report || entry.payload || entry.data || entry;
      const tile = reportTile({...entry, ...report, source: "database"});
      const button = el("button", {type: "button", class: "report-tile", onclick: (event) => action(event.currentTarget, async () => {
        const runId = report.run_id || entry.run_id || identifier(entry);
        const restored = await api("/api/database/history/import", {method: "POST", body: {run_id: runId, ...(id ? {connection_id: id} : {})}});
        await loadReports();
        await openReport(identifier(restored.report || restored));
        navigate("reports");
      })}, [...tile.childNodes]);
      list.append(button);
    }
    operationResult("sync-result", data.status ? {status: data.status, count: reports.length, message: data.message} : {count: reports.length});
  }

  async function refreshAll() {
    if (state.refreshing) return;
    state.refreshing = true;
    try {
      if (!state.token) await session();
      const loaders = [loadGroups(), loadDevices(), loadJobs(), loadReports(), loadAssets()];
      if (state.features.database === true) loaders.push(loadConnections());
      const results = await Promise.allSettled(loaders);
      for (const result of results) if (result.status === "rejected") toast(result.reason.message || String(result.reason), "error");
    } finally { state.refreshing = false; }
  }
  async function poll() {
    if (state.polling || document.hidden) { setTimeout(poll, 2500); return; }
    state.polling = true;
    try {
      if (!state.online || !state.token) await session();
      await loadJobs();
      if (Date.now() - state.lastDeviceScan > 8000) await loadDevices();
      if (state.currentView === "reports") await loadReports();
    } catch (_) { setOnline(false); }
    finally { state.polling = false; setTimeout(poll, 2000); }
  }
  function wire() {
    window.addEventListener("hashchange", () => showView(location.hash.slice(1)));
    on("sidebar-toggle", "click", () => setSidebarCollapsed(!document.body.classList.contains("sidebar-collapsed"), true));
    on("theme-toggle", "click", () => { const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = theme; try { localStorage.setItem("riscv-console-theme", theme); } catch (_) {} });
    on("refresh-all", "click", (e) => action(e.currentTarget, refreshAll));
    on("groups-all", "click", () => { state.selectedGroups = new Set(state.groups.map((g) => g.id)); renderGroups(); });
    on("groups-clear", "click", () => { state.selectedGroups.clear(); renderGroups(); });
    const applyGroups = () => { try { state.selectedGroups = new Set(parseGroups($("group-numbers").value, state.groups)); renderGroups(); } catch (error) { $("group-input-error").textContent = error.message; } };
    on("groups-apply", "click", applyGroups); on("group-numbers", "keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); applyGroups(); } });
    on("run-devices-refresh", "click", (e) => action(e.currentTarget, loadDevices));
    on("parallel-run", "change", updateSelection); on("run-asset", "change", updateSelection);
    on("run-mode", "change", () => { const mode = $("run-mode").value; $("run-asset-field").hidden = mode !== "asset"; $("run-mode-help").textContent = mode === "demo" ? "Offline workflow validation only. This does not execute a physical board." : mode === "asset" ? "Execute an uploaded asset through its declared, supported contract." : "Compile and execute selected groups on the chosen boards."; updateSelection(); });
    on("start-run", "click", (e) => action(e.currentTarget, startRun));
    on("jobs-refresh", "click", (e) => action(e.currentTarget, loadJobs));
    on("jobs-search", "input", applyJobFilters); on("jobs-status-filter", "change", applyJobFilters); on("jobs-kind-filter", "change", applyJobFilters);
    on("jobs-profile-filter", "change", applyJobFilters); on("jobs-group-filter", "change", applyJobFilters);
    on("jobs-filter-toggle", "click", () => { jobVisibility.filtersExpanded = !jobVisibility.filtersExpanded; renderJobFilterControls(); });
    on("jobs-clear-filters", "click", clearJobFilters);
    on("jobs-clear", "click", requestJobClear); on("jobs-clear-confirm", "click", confirmJobClear); on("jobs-clear-cancel", "click", closeJobClear);
    on("jobs-clear-dialog", "cancel", (e) => { e.preventDefault(); closeJobClear(); });
    on("open-latest-job", "click", () => { if (state.jobs.length) state.selectedJob = identifier(state.jobs[0]); navigate("jobs"); loadJobDetail().catch((e) => toast(e.message, "error")); });
    on("cancel-job", "click", (e) => action(e.currentTarget, cancelJob));
    on("reports-refresh", "click", (e) => action(e.currentTarget, loadReports));
    on("reports-more", "click", (e) => action(e.currentTarget, () => loadReports(true)));
    wireReportLibraryControls();
    wireReportControls();
    on("report-import", "change", async () => { const file = $("report-import").files[0]; if (!file) return; try { await importReport(file); } catch (error) { toast(error.message, "error"); } finally { $("report-import").value = ""; } });
    on("devices-refresh", "click", (e) => action(e.currentTarget, loadDevices)); on("device-inspect", "change", renderDeviceDetails);
    on("confirm-device", "click", (e) => action(e.currentTarget, confirmDevice));
    on("model-form", "submit", (e) => { e.preventDefault(); action(e.submitter || $("model-form").querySelector("button"), saveModel); });
    on("check-catalog", "click", (e) => action(e.currentTarget, () => checkCatalog(false)));
    on("catalog-file", "change", async () => { state.catalogFile = null; $("apply-catalog").disabled = true; const file = $("catalog-file").files[0]; if (!file) return; try { const data = JSON.parse(await file.text()); if (!data || typeof data !== "object" || Array.isArray(data)) throw new Error("Catalog must be a JSON object."); state.catalogFile = data; $("apply-catalog").disabled = false; } catch (error) { toast(`Cannot read catalog: ${error.message}`, "error"); } });
    on("apply-catalog", "click", (e) => action(e.currentTarget, applyCatalog));
    on("assets-refresh", "click", (e) => action(e.currentTarget, loadAssets)); on("asset-inspect", "change", renderAsset);
    on("asset-files", "change", () => { const files = [...$("asset-files").files]; $("asset-upload-preview").replaceChildren(...files.map((file) => el("div", {class: "selected-file"}, [el("span", {text: file.name}), el("span", {text: `${(file.size / 1024).toFixed(1)} KB`})]))); $("upload-assets").disabled = !files.length; });
    on("upload-assets", "click", (e) => action(e.currentTarget, uploadAssets));
    on("validate-asset-static", "click", (e) => action(e.currentTarget, () => validateAsset(false))); on("validate-asset-execute", "click", (e) => action(e.currentTarget, () => validateAsset(true)));
    for (const verb of ["check", "install", "clear"]) on(`dependency-${verb}`, "click", (e) => action(e.currentTarget, () => maintenance(verb)));
    on("dependency-clear-confirm", "click", (e) => action(e.currentTarget, confirmDependencyClear));
    on("dependency-clear-cancel", "click", () => closeDependencyClear());
    on("dependency-clear-dialog", "cancel", (e) => { e.preventDefault(); closeDependencyClear(); });
    on("dependency-clear-dialog", "close", () => { dependencyClearPending = null; });
    on("dependency-profile", "change", () => { renderDependencies(); loadDependencyDetail($("dependency-profile").value); });
    on("dependency-open-jobs", "click", () => navigate("jobs"));
    on("db-type", "change", () => { $("db-port").value = $("db-type").value === "mssql" ? "1433" : "3306"; databaseFields(); });
    on("saved-connection", "change", selectConnection); on("database-refresh", "click", (e) => action(e.currentTarget, loadConnections));
    on("db-test", "click", (e) => action(e.currentTarget, testDatabase));
    on("database-form", "submit", (e) => { e.preventDefault(); action(e.submitter || $("db-connect"), connectDatabase); });
    on("db-sync", "click", (e) => action(e.currentTarget, syncDatabase)); on("db-history", "click", (e) => action(e.currentTarget, databaseHistory));
    on("database-history-more", "click", (e) => action(e.currentTarget, () => databaseHistory(true)));
    on("server-stop", "click", (e) => action(e.currentTarget, async () => { await api("/api/server/stop", {method: "POST", body: {}}); toast("Console shutdown requested. Independent execution workers continue until completed or cancelled."); setOnline(false); }));
    document.addEventListener("visibilitychange", () => { if (!document.hidden) loadJobs().catch(() => setOnline(false)); });
  }
  async function boot() {
    initializeSidebar();
    try { const theme = localStorage.getItem("riscv-console-theme"); if (["dark", "light"].includes(theme)) document.documentElement.dataset.theme = theme; } catch (_) {}
    initializeDefinitions(); wire(); databaseFields();
    try { await session(); showView(location.hash.slice(1)); await refreshAll(); await checkCatalog(true); }
    catch (error) { showView(location.hash.slice(1)); setOnline(false); toast(error.message, "error"); }
    setTimeout(poll, 2000);
  }
  window.ConsoleUI = {parseGroups};
  boot();
})();
