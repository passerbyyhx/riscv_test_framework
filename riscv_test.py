#!/usr/bin/env python3
"""Command-line adapter over the shared application services."""
from __future__ import annotations
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from common.version import __version__, RESULT_SCHEMA_VERSION

def _json(value):
    print(json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False))

def _mapping(text):
    value = json.loads(text)
    if not isinstance(value, dict):
        raise argparse.ArgumentTypeError("Expected a JSON object")
    return value

def _progress(event):
    if event["kind"] == "log":
        print(event.get("text", event.get("message", "")), end="", flush=True)
    elif "current" in event:
        current, total = event["current"], event.get("total")
        if total:
            fraction = max(0, min(1, current / total))
            bar = "#" * int(24 * fraction)
            print(f"[{bar:<24}] {current}/{total} {event.get('unit', '')}", flush=True)
        else:
            print(f"{event['phase']}: {current} {event.get('unit', '')}", flush=True)
    else:
        print(f"[{event['phase']}] {event['kind']}", flush=True)

def parser():
    root = argparse.ArgumentParser(description="RISC-V Test Framework: native boards, upstream ACT4, and simulator adapters")
    root.add_argument("--version", action="version", version=__version__)
    commands = root.add_subparsers(dest="command", required=True)
    catalog = commands.add_parser("catalog", help="Discover tests without installing tools or running hardware")
    catalog.add_argument("--provider", required=True)
    catalog.add_argument("--provider-options", type=_mapping, default={})
    catalog.add_argument("--output", type=Path)
    plan = commands.add_parser("plan", help="Produce a content-addressed, read-only execution plan")
    plan.add_argument("--provider", required=True)
    plan.add_argument("--target", type=Path, required=True)
    plan.add_argument("--provider-options", type=_mapping, default={})
    plan.add_argument("--options", type=_mapping, default={})
    plan.add_argument("--options-file", type=Path, help="YAML or JSON options; avoids shell JSON quoting")
    plan.add_argument("--provider-options-file", type=Path)
    plan.add_argument("--timing-repeats", type=int, help="Native per-case samples; default 10000")
    plan.add_argument("--select", action="append")
    plan.add_argument("--strict", action="store_true")
    plan.add_argument("--output", type=Path, required=True)
    run = commands.add_parser("run", help="Execute an unchanged saved plan")
    run.add_argument("plan", type=Path)
    run.add_argument("--output", type=Path)
    run.add_argument("--idempotency-key")
    status = commands.add_parser("status")
    status.add_argument("run_dir", type=Path)
    events = commands.add_parser("events", help="Replay persisted events")
    events.add_argument("run_dir", type=Path)
    events.add_argument("--after", type=int, default=0)
    cancel = commands.add_parser("cancel")
    cancel.add_argument("run_dir", type=Path)
    report = commands.add_parser("report", help="Regenerate reports from saved evidence, without target access")
    report.add_argument("run_dir", type=Path)
    native = commands.add_parser("native", help="Preserve the original ACT4 v3.1 command line after --")
    native.add_argument("args", nargs=argparse.REMAINDER)
    upstream = commands.add_parser("upstream", help="Run an original upstream operation after --")
    upstream.add_argument("operation")
    upstream.add_argument("--root", type=Path)
    upstream.add_argument("--python")
    upstream.add_argument("--execution-config", type=Path)
    upstream.add_argument("--native", action="store_true", help="Use the current host environment instead of a managed container")
    upstream.add_argument("args", nargs=argparse.REMAINDER)
    materialize = commands.add_parser("materialize", help="Expand the pinned upstream source into a new directory")
    materialize.add_argument("destination", type=Path)
    for name in ("setup", "doctor", "setup-plan"):
        setup = commands.add_parser(name)
        setup.add_argument("--profile", choices=["core", "native", "upstream"], default="core")
        setup.add_argument("--config", type=Path)
    return root

def main(argv=None):
    args = parser().parse_args(argv)
    try:
        return execute(args)
    except (ValueError, OSError, ImportError, RuntimeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

def execute(args):
    if args.command == "native":
        from native_compat import main as native_main
        return native_main(args.args[1:] if args.args[:1] == ["--"] else args.args)
    if args.command == "catalog":
        from common.registry import resolve
        provider = resolve("provider", args.provider)
        items = provider.discover(args.provider_options)
        value = {"schema_version": "1.0", "provider": args.provider, "count": len(items), "items": [asdict(x) for x in items]}
        if hasattr(provider, "last_discovery"):
            value["discovery"] = provider.last_discovery
        if args.provider == "upstream":
            from providers.upstream import inventory
            value["inventory"] = inventory()
        if args.output:
            args.output.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
            print(f"Catalog: {args.output} ({len(items)} entries)")
        else:
            _json(value)
    elif args.command == "plan":
        from common.configuration import load_target, read_mapping
        from common.services.planning import create_plan, digest_file
        target = load_target(args.target)
        options = {**(read_mapping(args.options_file) if args.options_file else {}), **args.options}
        provider_options = {**(read_mapping(args.provider_options_file) if args.provider_options_file else {}), **args.provider_options}
        if args.timing_repeats is not None:
            if args.provider != "native":
                raise ValueError("--timing-repeats applies only to native per-case measurements")
            options["timing_repeats"] = args.timing_repeats
        plan = create_plan(args.provider, target, provider_options, args.select, options, args.strict,
                           {str(args.target.resolve()): digest_file(args.target)})
        args.output.write_text(json.dumps(plan.to_dict(), indent=2) + "\n", encoding="utf-8")
        print(f"Plan: {args.output}; scheduled entries: {len(plan.items)}; identity: {plan.plan_id}")
    elif args.command == "run":
        from common.models import RunPlan
        from common.riscv_project_path import results_root
        from common.services.runs import run_plan
        plan = RunPlan.from_dict(json.loads(args.plan.read_text(encoding="utf-8")))
        result = run_plan(plan, args.output or results_root(), idempotency_key=args.idempotency_key, subscriber=_progress)
        print(f"Status: {result['status']}\nResults: {result['run_dir']}")
        return 0 if result["status"] in {"PASS", "COMPLETED"} and not result.get("report_error") else 1
    elif args.command == "status":
        _json(json.loads((args.run_dir / "state.json").read_text(encoding="utf-8")))
    elif args.command == "events":
        from common.services.events import EventStore
        for event in EventStore(args.run_dir / "events.jsonl", "", "").replay(args.after):
            print(json.dumps(event))
    elif args.command == "cancel":
        from common.services.runs import request_cancel
        _json(request_cancel(args.run_dir))
    elif args.command == "report":
        from reporters import generate
        file = args.run_dir / "state.json"
        if not file.exists():
            file = args.run_dir / "report.json"
        data = json.loads(file.read_text(encoding="utf-8"))
        if data.get("schema_version") != RESULT_SCHEMA_VERSION:
            raise ValueError("Use native report --run-dir for legacy ACT4 results")
        for path in generate(data, args.run_dir):
            print(f"Report: {path}")
    elif args.command == "materialize":
        from providers.upstream import materialize
        print(materialize(args.destination))
    elif args.command == "upstream":
        from backends.upstream import passthrough
        from common.configuration import read_mapping
        from common.riscv_project_path import ROOT
        if args.native and args.execution_config:
            raise ValueError("Choose --native or --execution-config, not both")
        placement = read_mapping(args.execution_config) if args.execution_config else None
        managed_profile = ROOT / ".toolchains" / "upstream-execution.json"
        if not args.native and placement is None and managed_profile.exists():
            placement = read_mapping(managed_profile)
        result = passthrough(args.operation, args.args[1:] if args.args[:1] == ["--"] else args.args,
                             root=args.root, python=args.python, execution=placement,
                             emit=lambda kind, **payload: _progress({"kind": kind, **payload}))
        return result.returncode if result.returncode is not None else 2
    elif args.command in {"setup", "doctor", "setup-plan"}:
        from common.configuration import read_mapping
        from toolchains import manager
        config = read_mapping(args.config) if args.config else None
        method = {"setup": manager.setup, "doctor": manager.doctor, "setup-plan": manager.plan}[args.command]
        result = method(args.profile, config=config)
        _json(result)
        return 0 if result.get("status") not in {"ERROR", "BLOCKED", "NOT_READY", "UNSUPPORTED"} else 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
