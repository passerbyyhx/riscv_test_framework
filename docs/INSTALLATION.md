# Installation and managed environments

This release includes Windows PowerShell and POSIX shell launchers. They acquire a checksum-pinned `uv` executable, use it to obtain Python 3.12.12, create this checkout's `.venv`, and install exact dependency versions with distribution hashes. No preactivated virtual environment is required. Global PATH, Git settings, and shell profiles are not edited.

The initial downloads require network access to GitHub and Python package distribution servers. On Unix, `sh`, `curl`, `tar`, and either `sha256sum` or `shasum` must already exist. On Windows, use 64-bit PowerShell and the normal Windows archive/network cmdlets. If Windows blocks downloaded scripts, review the downloaded source and use the operating system's normal unblock procedure; this project does not change machine execution policy.

## Quick start

From the extracted project directory in PowerShell:

```powershell
.\setup.ps1
.\run.ps1 --version
.\run.ps1 doctor --profile core
```

On macOS or Linux:

```sh
sh ./setup.sh
sh ./run.sh --version
sh ./run.sh doctor --profile core
```

`run.ps1` and `run.sh` select the project environment directly. If it is absent, they run core setup once. They do not activate an unrelated virtual environment, and they do not reinstall compilers on every test invocation.

Exception: `setup-plan` is routed before that automatic setup. It uses an
already available Python 3.11+ or fails with a no-bootstrap explanation. Planning
does not create the core environment merely because `.venv` is absent.

The core environment includes YAML configuration, serial communication and HTML/PDF reporting dependencies. The upstream ACT4 framework keeps its own Python/Ruby/toolchain environment inside a Linux container. ESP-IDF retains its own compatible Python environment. This separation is intentional.

## ESP32-C6 boards

For an existing functioning ESP-IDF terminal, run:

```powershell
.\setup.ps1 -Profile native
```

This adopts the active `IDF_PATH`, verifies the SDK, installs pinned serial/report dependencies into the SDK Python environment, and records local paths in `.toolchains/native-paths.json`. Subsequent native runs can export the SDK environment in a child process from an ordinary terminal. The checked-in native adapter also accepts an explicit `toolchain` configuration.

To adopt an installation without opening an IDF terminal, create a local JSON file:

```json
{
  "schema_version": "1.0",
  "idf_path": "C:/esp/v6.1/esp-idf",
  "idf_tools_path": "C:/Espressif/tools",
  "idf_python": "C:/Espressif/tools/python/v6.1/venv/Scripts/python.exe",
  "idf_version": "v6.1"
}
```

These paths are an example; the core contains no user-specific Windows paths. Then run:

```powershell
.\setup.ps1 -Profile native -Config .\environment.local.json
```

For a fresh installation, run the native setup command without an active `IDF_PATH` or an adopted SDK path. Setup downloads verified EIM v0.20.1 and requests ESP-IDF v6.1 for ESP32-C6 under `.toolchains/esp`. It verifies the version actually installed before returning `READY`. EIM can reuse an existing repository and ignore a requested version, so an exit code alone is insufficient.

Windows EIM can install prerequisites and may require administrator approval. macOS/Linux EIM checks prerequisites but does not automatically install every OS package. Resolve its explicit package-manager prerequisite message, then repeat the same setup command. USB access remains native to the host; Docker/WSL USB forwarding is not required by the board path.

`doctor --profile native` checks the SDK version, esptool, CMake, Ninja, the ESP RISC-V compiler, and serial/report imports. It does not flash a board and does not prove a hardware test passed.

Version 0.2.2 records the selected SDK, tools root and SDK Python with their
configuration sources. It checks the actual SDK tools manifest, supported target,
required version directories, interpreter identity, SDK version and tool export.
`IDF_TOOLS_PATH` names the root above `tools/<tool>/<version>`, not an arbitrary
directory containing tool executables. An EIM exit code or requested TOML path
alone does not prove that the observed installation has the expected layout.

Missing SDK, missing tools, mismatched roots/versions and probe failures remain
separate diagnostic results. Repairing the source does not install a missing SDK.
The UI preserves adopted external SDKs and rejects unowned project directories;
the explicit CLI adoption commands above retain their documented installation
scope. Automatic setup never substitutes a global Python as the SDK package
installation destination. The console, core and SDK Python environments remain
separate.

## Full upstream ACT4 environment

A working Docker engine configured for Linux containers is required. Installing Docker Desktop/WSL, accepting its terms, system reboots, and administrator privileges remain operating-system actions. The launcher does not silently install or enable them.

```powershell
.\setup.ps1 -Profile upstream
```

```sh
sh ./setup.sh --profile upstream
```

This verifies/materializes the entire supplied upstream snapshot and builds its provided Dockerfile. The GCC source build can take substantial time. The produced immutable local image ID is recorded in `.toolchains/upstream-image.txt`. Setup also writes `.toolchains/upstream-execution.json`; the upstream CLI uses that profile automatically. Use `upstream --native --root DIR OPERATION -- ARGS` to explicitly select the current host environment, or `--execution-config FILE` to select another declared environment. The source snapshot and major versions are pinned, but upstream's apt packages and mise installer are not fully hermetic; this route is a locally recorded build, not a promise of bit-reproducible images.

A verified prebuilt image avoids rebuilding the compiler. Select it in local configuration:

```json
{
  "schema_version": "1.0",
  "image": "your-registry/act4@sha256:REPLACE_WITH_THE_REAL_64_CHARACTER_DIGEST",
  "container_platform": "linux/amd64"
}
```

The placeholder above deliberately fails validation until replaced with a real digest. Mutable tags such as `latest` are rejected. No public prebuilt image or digest is invented by this release. On Apple Silicon, the default source-build platform is `linux/arm64`; select `linux/amd64` explicitly if your selected toolchain requires emulation. Backend execution must use the same architecture and recorded image identity.

The upstream image provides the supplied ACT4 build/reference environment. It does not automatically include every optional DUT simulator or commercial coverage tool. Wally/Verilator, other simulators, and licensed Questa/VCS profiles require the corresponding validated tool environment; an available catalog entry is not proof its backend is installed.

## Planning, offline use and mirrors

Read-only planning does not download tools, install dependencies, compile firmware or create output directories:

```powershell
.\run.ps1 setup-plan --profile native
```

```sh
python3 scripts/bootstrap.py --plan --profile upstream
```

The standalone `setup.ps1 -Plan` / `setup.sh --plan` path requires an existing Python 3.11+ to keep planning free of bootstrap side effects.

Offline setup requires the previously verified uv archive, managed Python and dependency caches. Pass `-Offline` on PowerShell or `--offline` on POSIX. A fresh machine cannot bootstrap offline without a prepared cache. Native SDK installation additionally requires a predownloaded EIM `.zst` archive and its SHA-256 in `eim_local_archive` and `eim_local_archive_sha256`; the archive is passed to EIM without unpacking. Upstream offline setup requires an existing digest-pinned Docker image.

`RVT_UV_MIRROR` changes the base URL for the pinned uv asset; expected hashes remain unchanged. The environment `mirror` setting does the same for EIM. Standard `HTTPS_PROXY` and package-manager index configuration are inherited. URLs never carry a license or integrity bypass. Partial Python-managed artifact downloads can resume with HTTP Range support; all complete downloads are checked before installation. The initial Windows uv download retries from the beginning after interruption.

## Configuration and evidence

Environment JSON accepts only documented fields:

| Field | Meaning |
|---|---|
| `schema_version` | Must be `1.0` |
| `uv_path` | Explicit verified uv executable path |
| `offline`, `mirror` | Download policy |
| `idf_path`, `idf_tools_path`, `idf_python`, `idf_version` | Adopted SDK and its exact release |
| `eim_path`, `eim_config` | Pinned EIM executable or custom TOML settings |
| `eim_local_archive`, `eim_local_archive_sha256` | Verified offline SDK archive |
| `image`, `container_platform`, `container_engine` | Digest-pinned Linux image and runtime |
| `build_source`, `image_tag`, `upstream_source` | Local upstream source-build settings |
| `env` | Explicit child-process string environment overrides |

Custom EIM TOML must declare `idf_path` and `tool_install_folder_name`. Setup verifies the resulting installation instead of trusting the requested path. Credentials belong in the operating system or environment, not checked-in profiles.

`toolchains/manifest.json` pins uv/EIM artifacts and selected Python/IDF releases. `toolchains/bootstrap-lock.tsv` provides the same uv hashes to the pre-Python launchers. `toolchains/requirements-core.lock` pins all core dependency distributions using SHA-256 hashes retrieved from PyPI. `.toolchains/*-environment.json` records actual probe results and lock digests. A failed readiness check stays `NOT_READY`.

Only one setup process may hold `.toolchains/setup.lock`. A surviving lock after a crashed process must be reconciled before manual removal. Repeated setup reuses verified archives and repairs package requirements. If the managed core Python version changes, the old environment is preserved under `.toolchains/previous-core` before replacement. Upgrades are explicit lock changes, never an automatic pull of latest releases.

## Validation boundary

Automated tests cover verified cache reuse/repair, hash rejection, archive containment, version mismatch, read-only planning, configuration rejection, and path export parsing. Shell scripts receive syntax checks. This release has not been installed from scratch on Windows, macOS, or a clean Linux host in the development environment; those matrix checks and real-board smoke tests remain required acceptance evidence. Platform support is implemented routing, not a claim that every platform installation or DUT has already passed.

Official references:

- https://docs.astral.sh/uv/getting-started/installation/
- https://github.com/astral-sh/uv/releases/tag/0.13.7
- https://github.com/espressif/idf-im-ui/releases/tag/v0.20.1
- https://docs.espressif.com/projects/idf-im-ui/en/latest/headless_usage.html
- https://docs.espressif.com/projects/idf-im-ui/en/latest/cli_configuration.html
- https://docs.espressif.com/projects/idf-im-ui/en/latest/after_installing.html
