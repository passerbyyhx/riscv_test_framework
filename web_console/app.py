"""HTTP adapter for the local test console. Hardware runs stay in workers."""
from __future__ import annotations

from collections import Counter
from contextlib import asynccontextmanager
import hashlib
import io
import json
from pathlib import Path
import secrets
import threading
import zipfile
from urllib.parse import urlsplit

from fastapi import Body, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from common.riscv_project_path import ROOT
from common.version import __version__
from web_console.settings import DATABASE_FEATURE_ENABLED, ConsoleSettings, json_safe, user_state_dir
from web_console.revision import source_revision


def create_app(*, state_dir=None, project_dir=None, shutdown_callback=None,
               enable_database=DATABASE_FEATURE_ENABLED) -> FastAPI:
    settings = ConsoleSettings(Path(project_dir or ROOT).resolve(), Path(state_dir or user_state_dir()).resolve(),
                               database_enabled=enable_database)
    features = {"database": settings.database_enabled, "all_dependencies": True}
    running_revision = source_revision(settings.project_dir)
    settings.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    services = {}
    service_lock = threading.RLock()
    ingestion_lock = threading.Lock()
    ingestion_errors = {}
    ingested_revisions = {}

    def service(name):
        with service_lock:
            if name not in services:
                if name == "jobs":
                    from web_console.jobs import JobManager
                    services[name] = JobManager(settings.project_dir, settings.state_dir)
                elif name == "history":
                    from web_console.history import HistoryStore
                    services[name] = HistoryStore(settings.state_dir)
                elif name == "database":
                    from web_console.history import DatabaseManager
                    services[name] = DatabaseManager(settings.state_dir)
                elif name == "devices":
                    from web_console.devices import DeviceRegistry
                    services[name] = DeviceRegistry(settings.state_dir, settings.project_dir)
                elif name == "assets":
                    from web_console.assets import AssetStore
                    services[name] = AssetStore(settings.state_dir, settings.project_dir)
                else:
                    raise KeyError(name)
            return services[name]

    @asynccontextmanager
    async def lifespan(_app):
        stop = threading.Event()
        def reconcile():
            while not stop.is_set():
                try:
                    archive_finished_jobs()
                    if settings.database_enabled:
                        db = service("database")
                        if db.status().get("active_id"):
                            db.sync()
                except Exception as error:
                    # Canonical results remain on disk while connection work retries.
                    app.state.reconciliation_warning = type(error).__name__
                stop.wait(3)
        worker = threading.Thread(target=reconcile, name="console-history-sync", daemon=True)
        worker.start()
        try:
            yield
        finally:
            stop.set()
            worker.join(timeout=0.5)
            # Running jobs are owned by detached workers, not the HTTP connection.
            for item in list(services.values()):
                close = getattr(item, "close", None)
                if close:
                    close()

    app = FastAPI(title="RISC-V Test Console", version=__version__, lifespan=lifespan)
    app.state.settings = settings
    app.state.service = service

    @app.middleware("http")
    async def local_boundary(request: Request, call_next):
        hostname = request.url.hostname
        if hostname not in {"127.0.0.1", "localhost", "::1"}:
            return JSONResponse({"detail": "Only local console hosts are accepted"}, status_code=400)
        client = request.client.host if request.client else None
        if client not in {None, "127.0.0.1", "::1", "testclient"}:
            return JSONResponse({"detail": "Only local clients are accepted"}, status_code=403)
        length = request.headers.get("content-length", "0")
        maximum = settings.max_report_bytes if request.url.path == "/api/reports/import" else settings.max_upload_bytes
        if not length.isdigit() or int(length) > maximum + 1024 * 1024:
            return JSONResponse({"detail": "Request exceeds the upload limit"}, status_code=413)
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            token = request.headers.get("x-console-token", "")
            if not secrets.compare_digest(token, settings.token):
                return JSONResponse({"detail": "A valid local console token is required"}, status_code=403)
            origin = request.headers.get("origin")
            if origin:
                parsed = urlsplit(origin)
                if parsed.scheme not in {"http", "https"} or parsed.netloc.casefold() != request.url.netloc.casefold():
                    return JSONResponse({"detail": "Cross-origin changes are not accepted"}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.path == "/" or request.url.path.startswith(("/api/", "/static/")):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(ValueError)
    async def invalid_request(_request, error):
        return JSONResponse({"detail": str(error)}, status_code=422)

    @app.exception_handler(KeyError)
    async def missing(_request, _error):
        return JSONResponse({"detail": "The requested record does not exist"}, status_code=404)

    @app.exception_handler(ImportError)
    async def unavailable(_request, _error):
        return JSONResponse({"detail": "An optional dependency is unavailable; check the Dependencies page"}, status_code=503)

    @app.exception_handler(FileNotFoundError)
    async def missing_file(_request, _error):
        return JSONResponse({"detail": "The requested local record does not exist"}, status_code=404)

    @app.exception_handler(RuntimeError)
    async def blocked_operation(_request, error):
        return JSONResponse({"detail": str(error)}, status_code=409)

    def response(value, status_code=200):
        return JSONResponse(json_safe(value), status_code=status_code)

    def archive_finished_jobs():
        with ingestion_lock:
            history = service("history")
            manager = service("jobs")
            for summary in manager.list_jobs():
                if summary.get("kind") != "run" or summary.get("status") in {"RUNNING", "QUEUED", "WAITING_RESOURCES", "CANCELLATION_REQUESTED"}:
                    continue
                try:
                    report_path = Path(summary.get("report_path") or manager.jobs_dir / summary["id"] / "report.json")
                    stat = report_path.stat()
                    revision = (stat.st_ino, stat.st_size, stat.st_mtime_ns)
                    if ingested_revisions.get(summary["id"]) == revision:
                        continue
                    report = manager.get_job(summary["id"]).get("result")
                    if isinstance(report, dict):
                        history.save(report, source="run")
                        ingested_revisions[summary["id"]] = revision
                        ingestion_errors.pop(summary["id"], None)
                except (OSError, ValueError, KeyError) as error:
                    ingestion_errors[summary["id"]] = {"job_id": summary["id"], "error": str(error)}

    async def uploaded_bytes(file: UploadFile, maximum=None):
        maximum = settings.max_upload_bytes if maximum is None else maximum
        chunks, total = [], 0
        while chunk := await file.read(1024 * 1024):
            total += len(chunk)
            if total > maximum:
                raise HTTPException(413, "File exceeds the upload limit")
            chunks.append(chunk)
        return b"".join(chunks)

    @app.get("/api/health")
    def health():
        return {"status": "ready", "version": __version__, "access_scope": "local",
                "project_fingerprint": settings.project_fingerprint,
                 "source_revision": running_revision,
                "hardware_verified": False, "features": features}

    @app.get("/api/session")
    def session():
        return {"token": settings.token, "version": __version__, "access_scope": "local", "features": features}

    @app.get("/api/groups")
    def groups():
        from providers.native import NativeProvider
        counts = Counter(item.metadata["operation"] for item in NativeProvider().discover({}))
        snapshot = [{"id": name, "name": name, "index": index, "case_count": count}
                    for index, (name, count) in enumerate(counts.items(), 1)]
        digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True).encode()).hexdigest()
        return {"groups": snapshot, "catalog_id": digest}

    @app.get("/api/jobs")
    def jobs():
        return response({"jobs": service("jobs").list_jobs()})

    @app.post("/api/runs", status_code=202)
    def submit_run(body: dict = Body(...)):
        body = {"reconnect_attempts": 3, "auto_reset": False, **body}
        registry = service("devices")
        body["catalog_snapshot"] = registry.catalog_snapshot()
        boards = body.get("boards")
        if isinstance(boards, list):
            profiles = {p["id"]: p for p in registry.list_profiles()}
            connected = registry.discover().get("devices", [])
            pinned = []
            for board in boards:
                if not isinstance(board, dict) or board.get("profile_id") not in profiles:
                    raise ValueError("Select an available model profile for each board")
                matches = [device for device in connected if board.get("port") in device.get("ports", [device.get("port")])]
                if len(matches) != 1:
                    raise ValueError("Select a uniquely connected device; rediscover before running")
                from web_console.device_guard import snapshot_device
                observed = snapshot_device(matches[0], board["port"])
                if board.get("identity_id") not in (None, observed["identity_id"]):
                    raise ValueError("Selected device identity changed; rediscover before running")
                pinned.append({**board, "identity_id": observed["identity_id"],
                               "device_snapshot": observed, "snapshot": profiles[board["profile_id"]]})
            body["boards"] = pinned
            body["board_snapshots"] = pinned
        if body.get("mode", "native") == "native":
            current = groups()
            if body.get("catalog_id") and body["catalog_id"] != current["catalog_id"]:
                raise HTTPException(409, "The instruction catalog changed; refresh and select again")
            chosen = body.get("groups", [])
            names = {g["id"] for g in current["groups"]}
            if not isinstance(chosen, list) or not chosen or not all(isinstance(g, str) for g in chosen):
                raise ValueError("Instruction groups must be a nonempty list of group names")
            if len(chosen) != len(set(chosen)) or any(g not in names for g in chosen):
                raise ValueError("Select distinct instruction groups from the displayed catalog")
            body = {**body, "catalog_id": current["catalog_id"]}
        return response(service("jobs").submit_run(body), 202)

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str, include_result: bool = True):
        job = service("jobs").get_job(job_id, include_result=include_result)
        if job.get("kind") == "run" and job.get("result"):
            service("history").save(job["result"], source="run")
        return response(job)

    @app.get("/api/jobs/{job_id}/events")
    def events(job_id: str, after: int = 0):
        if after < 0:
            raise ValueError("Event sequence cannot be negative")
        return response({"events": list(service("jobs").events(job_id, after))})

    @app.get("/api/jobs/{job_id}/log")
    def job_log(job_id: str, source: str = "diagnostics", after: int = Query(0, ge=0),
                limit: int = Query(16384, ge=256, le=65536)):
        return response(service("jobs").get_log(job_id, source=source, after=after, limit=limit))

    @app.post("/api/jobs/{job_id}/cancel")
    def cancel(job_id: str):
        return response(service("jobs").cancel(job_id))

    @app.post("/api/dependencies/{action}", status_code=202)
    def dependencies(action: str, body: dict = Body(default={})):
        if action not in {"check", "install", "clear"}:
            raise ValueError("Unknown dependency action")
        return response(service("jobs").submit_maintenance(action, body.get("profile", "core")), 202)

    @app.get("/api/reports")
    def reports(limit: int = Query(200, ge=1, le=1000), offset: int = Query(0, ge=0)):
        archive_finished_jobs()
        rows = service("history").list_reports(limit=limit + 1, offset=offset)
        has_more = len(rows) > limit
        return response({"reports": rows[:limit], "warnings": list(ingestion_errors.values()),
                         "limit": limit, "offset": offset, "has_more": has_more,
                         "next_offset": offset + limit if has_more else None})

    @app.post("/api/reports/import")
    async def import_report(file: UploadFile = File(...)):
        from web_console.report_io import import_csv
        content = await uploaded_bytes(file, settings.max_report_bytes)
        def parse_and_save():
            return service("history").save(import_csv(content), source="csv")
        return response(await run_in_threadpool(parse_and_save))

    @app.get("/api/reports/{report_id}")
    @app.get("/api/report")
    def get_report(report_id: str):
        return response(service("history").get_report(report_id))

    @app.get("/api/reports/{report_id}/export")
    @app.get("/api/report/export")
    def export_report(report_id: str, format: str = "csv"):
        from web_console.report_io import export_csv, export_pdf, render_report_html
        report = service("history").get_report(report_id)
        safe_name = "report-" + hashlib.sha256(report_id.encode()).hexdigest()[:12]
        if format == "csv":
            content, mime = export_csv(report), "text/csv; charset=utf-8"
        elif format == "pdf":
            content, mime = export_pdf(report), "application/pdf"
        elif format == "html":
            content, mime = render_report_html(report), "text/html; charset=utf-8"
        else:
            raise ValueError("Choose csv, pdf or html")
        return Response(content=content, media_type=mime,
                        headers={"Content-Disposition": f'attachment; filename="{safe_name}.{format}"'})

    @app.get("/api/devices")
    def devices():
        value = service("devices").discover()
        return response(value if isinstance(value, dict) else {"devices": value})

    @app.get("/api/board-profiles")
    def board_profiles():
        return response({"profiles": service("devices").list_profiles()})

    @app.post("/api/board-profiles")
    def save_profile(body: dict = Body(...)):
        return response(service("devices").save_profile(body))

    @app.post("/api/devices/confirm")
    def confirm_device(body: dict = Body(...)):
        return response(service("devices").confirm(body["device_id"], body["profile_id"], body.get("alias", "")))

    @app.get("/api/catalog/update")
    def check_catalog():
        return response(service("devices").check_updates())

    @app.post("/api/catalog/update")
    def update_catalog(body: dict = Body(...)):
        return response(service("devices").apply_update(body))

    @app.get("/api/assets")
    def assets():
        return response({"assets": service("assets").list_assets()})

    @app.post("/api/assets/upload")
    async def upload_asset(file: UploadFile | None = File(default=None), files: list[UploadFile] | None = File(default=None)):
        selected = list(files or []) + ([file] if file else [])
        if not selected or len(selected) > 100:
            raise ValueError("Choose one file or at most 100 script/data bundle files")
        if len(selected) == 1:
            item = selected[0]
            content = await uploaded_bytes(item)
            return response(await run_in_threadpool(service("assets").upload, item.filename or "upload", content))
        contents, seen, total = [], set(), 0
        for item in selected:
            name = item.filename or ""
            if not name or name in {".", ".."} or "/" in name or "\\" in name or "\x00" in name:
                raise ValueError("Bundle uploads require distinct simple filenames")
            if name.casefold() in seen:
                raise ValueError("Bundle filenames must be unique across platforms")
            seen.add(name.casefold())
            content = await uploaded_bytes(item)
            total += len(content)
            if total > settings.max_upload_bytes:
                raise HTTPException(413, "The combined bundle exceeds the upload limit")
            contents.append((name, content))
        def store_bundle():
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as bundle:
                for name, content in contents:
                    bundle.writestr(name, content)
            return service("assets").upload("test-bundle.zip", stream.getvalue())
        return response(await run_in_threadpool(store_bundle))

    @app.post("/api/assets/{asset_id}/validate")
    def validate_asset(asset_id: str, body: dict = Body(default={})):
        if type(body.get("execute", False)) is not bool:
            raise ValueError("execute must be a boolean")
        return response(service("assets").validate(asset_id, execute=body.get("execute", False), target=body.get("target")))

    @app.get("/api/database/connections")
    def connections():
        db = service("database")
        return response({"connections": db.list_connections(), "status": db.status()})

    @app.post("/api/database/test")
    def test_database(body: dict = Body(...)):
        return response(service("database").test(body))

    @app.post("/api/database/connect")
    def connect_database(body: dict = Body(...)):
        db = service("database")
        connection = db.connect(body.get("connection_id", body))
        archive_finished_jobs()
        return response({**connection, "sync": db.sync()})

    @app.post("/api/database/connections")
    def save_connection(body: dict = Body(...)):
        return response(service("database").save_connection(body))

    @app.post("/api/database/disconnect")
    def disconnect_database():
        return response(service("database").disconnect())

    @app.post("/api/database/sync")
    def sync_database(body: dict = Body(default={})):
        archive_finished_jobs()
        return response(service("database").sync(connection_id=body.get("connection_id")))

    @app.get("/api/database/history")
    def database_history(connection_id: str | None = None, limit: int = Query(200, ge=1, le=1000),
                         offset: int = Query(0, ge=0)):
        rows = service("database").history(connection_id=connection_id, limit=limit + 1, offset=offset)
        has_more = len(rows) > limit
        return response({"reports": rows[:limit], "limit": limit, "offset": offset,
                         "has_more": has_more, "next_offset": offset + limit if has_more else None})

    @app.post("/api/database/history/{run_id}/import")
    def database_import(run_id: str, body: dict = Body(default={})):
        report = service("database").fetch_report(run_id, connection_id=body.get("connection_id"))
        return response(service("history").save(report, source="database"))

    @app.post("/api/database/history/import")
    def database_import_query(body: dict = Body(...)):
        run_id = body.get("run_id")
        if not isinstance(run_id, str) or not run_id:
            raise ValueError("A database run ID is required")
        return database_import(run_id, body)

    @app.post("/api/server/stop")
    def stop_server():
        if shutdown_callback is None:
            raise HTTPException(409, "Stop this service using its launcher terminal")
        threading.Timer(0.2, shutdown_callback).start()
        return {"status": "STOPPING", "workers": "Running worker jobs retain their own state"}

    static = Path(__file__).parent / "static"
    static.mkdir(exist_ok=True)
    @app.get("/", response_class=HTMLResponse)
    @app.get("/static/index.html", response_class=HTMLResponse)
    def index():
        path = static / "index.html"
        if not path.is_file():
            return HTMLResponse("<h1>RISC-V Test Console</h1><p>Console assets are unavailable.</p>", status_code=503)
        page = path.read_text(encoding="utf-8")
        for name in ("tokens.css", "app.css", "app.js"):
            page = page.replace(f'"/static/{name}"', f'"/static/{name}?rev={running_revision}"')
        return HTMLResponse(page)

    app.mount("/static", StaticFiles(directory=static), name="static")
    return app
