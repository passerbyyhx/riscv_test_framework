#!/usr/bin/env python3
"""Launcher target: standard-library-only setup before the core venv exists."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from toolchains.manager import doctor, plan, setup


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=["core", "native", "upstream"], default="core")
    parser.add_argument("--config", type=Path, help="Environment configuration in JSON")
    parser.add_argument("--plan", action="store_true", help="Print the environment plan without applying it")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--mirror", help="Mirror base URL for checksum-pinned EIM release assets")
    parser.add_argument("--uv-path", help="Verified uv executable selected by the OS launcher")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8")) if args.config else {}
    if args.offline:
        config["offline"] = True
    if args.mirror:
        config["mirror"] = args.mirror
    if args.uv_path:
        config["uv_path"] = args.uv_path
    try:
        if args.plan:
            result = plan(args.profile, root=ROOT, config=config)
        else:
            core = setup("core", root=ROOT, config=config)
            if core["status"] != "READY":
                print(json.dumps(core, indent=2)); return 2
            result = core if args.profile == "core" else setup(args.profile, root=ROOT, config=config)
        print(json.dumps(result, indent=2))
        return 0 if result["status"] in {"READY", "PLANNED"} else 2
    except (OSError, RuntimeError, ValueError) as error:
        print("Setup failed: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
