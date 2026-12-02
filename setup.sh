#!/bin/sh
# Bootstrap only inside this checkout; never modify shell profiles or global PATH.
set -eu
project_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
for arg in "$@"; do
    if [ "$arg" = '--plan' ]; then
        if ! command -v python3 >/dev/null 2>&1; then echo 'Pure planning requires an existing Python 3.11+; setup without --plan provisions it.' >&2; exit 2; fi
        exec python3 "$project_root/scripts/bootstrap.py" "$@"
    fi
done
uv_version=0.13.7
python_version=3.12.12
system_name=$(uname -s | tr '[:upper:]' '[:lower:]')
machine_name=$(uname -m)
case "$machine_name" in arm64) machine_name=aarch64 ;; amd64) machine_name=x86_64 ;; esac
platform_key="$system_name-$machine_name"
row=$(awk -F '\t' -v key="$platform_key" '$1 == key {print $2 " " $3}' "$project_root/toolchains/bootstrap-lock.tsv")
if [ -z "$row" ]; then echo "No verified bootstrap artifact for $platform_key" >&2; exit 2; fi
asset_name=${row%% *}
asset_sha=${row#* }
offline=${RVT_OFFLINE:-0}
for arg in "$@"; do if [ "$arg" = '--offline' ]; then offline=1; fi; done
managed="$project_root/.toolchains"
cache="$managed/downloads/uv-$uv_version"
mkdir -p "$cache" "$managed/bin"
archive="$cache/$asset_name"
checksum() {
    if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}';
    elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | awk '{print $1}';
    else echo 'A SHA-256 utility is required.' >&2; return 2; fi
}
if [ ! -f "$archive" ] || [ "$(checksum "$archive")" != "$asset_sha" ]; then
    if [ "$offline" = 1 ]; then echo "Verified offline bootstrap archive missing: $archive" >&2; exit 2; fi
    base=${RVT_UV_MIRROR:-https://github.com/astral-sh/uv/releases/download/$uv_version}
    curl --fail --location --retry 3 --continue-at - --output "$archive.partial" "$base/$asset_name"
    if [ "$(checksum "$archive.partial")" != "$asset_sha" ]; then
        rm -f "$archive.partial"
        echo 'Bootstrap SHA-256 mismatch; no binary executed.' >&2; exit 2
    fi
    mv "$archive.partial" "$archive"
fi
staging=$(mktemp -d "$managed/uv-stage.XXXXXX")
trap 'rm -rf "$staging"' EXIT HUP INT TERM
member=${asset_name%.tar.gz}/uv
tar -xzf "$archive" -C "$staging" "$member"
cp "$staging/$member" "$managed/bin/uv"
chmod +x "$managed/bin/uv"
export UV_PYTHON_INSTALL_DIR="$managed/python"
export UV_CACHE_DIR="$managed/uv-cache"
export UV_PYTHON_PREFERENCE=only-managed
if [ "$offline" = 1 ]; then export UV_OFFLINE=1; fi
"$managed/bin/uv" run --no-project --python "$python_version" "$project_root/scripts/bootstrap.py" --uv-path "$managed/bin/uv" "$@"
