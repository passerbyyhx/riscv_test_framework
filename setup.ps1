param(
    [ValidateSet('core','native','upstream')][string]$Profile = 'core',
    [string]$Config,
    [switch]$Plan,
    [switch]$Offline,
    [string]$Mirror
)
$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
if ($Plan) {
    $python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $python) { throw 'Pure planning requires an existing Python 3.11+; setup without -Plan provisions it.' }
    $arguments = @((Join-Path $projectRoot 'scripts/bootstrap.py'),'--plan','--profile',$Profile)
    if ($Config) { $arguments += @('--config',$Config) }
    if ($Offline) { $arguments += '--offline' }
    if ($Mirror) { $arguments += @('--mirror',$Mirror) }
    & $python.Source @arguments
    if ($LASTEXITCODE -ne 0) { throw "Planning exited with code $LASTEXITCODE" }
    return
}
$uvVersion = '0.13.7'
$pythonVersion = '3.12.12'
$architecture = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString().ToLowerInvariant()
if ($architecture -ne 'x64') { throw 'This Windows bootstrap currently supports x64 only.' }
$row = Import-Csv -Delimiter "`t" (Join-Path $projectRoot 'toolchains/bootstrap-lock.tsv') | Where-Object { $_.platform -eq 'windows-x86_64' }
if (-not $row) { throw 'No pinned Windows bootstrap artifact.' }
$managed = Join-Path $projectRoot '.toolchains'
$cache = Join-Path $managed "downloads/uv-$uvVersion"
$bin = Join-Path $managed 'bin'
$null = New-Item -ItemType Directory -Force $cache, $bin
$archive = Join-Path $cache $row.filename
$valid = (Test-Path $archive) -and ((Get-FileHash -Algorithm SHA256 $archive).Hash.ToLowerInvariant() -eq $row.sha256)
if (-not $valid) {
    if ($Offline -or $env:RVT_OFFLINE -eq '1') { throw "Verified offline bootstrap archive missing: $archive" }
    $base = if ($env:RVT_UV_MIRROR) { $env:RVT_UV_MIRROR.TrimEnd('/') } else { "https://github.com/astral-sh/uv/releases/download/$uvVersion" }
    Invoke-WebRequest -UseBasicParsing -Uri "$base/$($row.filename)" -OutFile "$archive.partial"
    if ((Get-FileHash -Algorithm SHA256 "$archive.partial").Hash.ToLowerInvariant() -ne $row.sha256) {
        Remove-Item "$archive.partial"
        throw 'Bootstrap SHA-256 mismatch; no binary executed.'
    }
    Move-Item -Force "$archive.partial" $archive
}
$staging = Join-Path $managed ('uv-stage-' + [guid]::NewGuid().ToString('N'))
try {
    Expand-Archive -Path $archive -DestinationPath $staging
    $executables = @(Get-ChildItem -Path $staging -Filter uv.exe -Recurse)
    if ($executables.Count -ne 1) { throw 'Expected exactly one uv.exe in the verified archive.' }
    $uv = Join-Path $bin 'uv.exe'
    Copy-Item -Force $executables[0].FullName $uv
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $managed 'python'
    $env:UV_CACHE_DIR = Join-Path $managed 'uv-cache'
    $env:UV_PYTHON_PREFERENCE = 'only-managed'
    if ($Offline -or $env:RVT_OFFLINE -eq '1') { $env:UV_OFFLINE = '1' }
    $arguments = @('run','--no-project','--python',$pythonVersion,(Join-Path $projectRoot 'scripts/bootstrap.py'),'--uv-path',$uv,'--profile',$Profile)
    if ($Config) { $arguments += @('--config',$Config) }
    if ($Plan) { $arguments += '--plan' }
    if ($Offline) { $arguments += '--offline' }
    if ($Mirror) { $arguments += @('--mirror',$Mirror) }
    & $uv @arguments
    if ($LASTEXITCODE -ne 0) { throw "Setup exited with code $LASTEXITCODE" }
} finally {
    if (Test-Path $staging) { Remove-Item -Recurse -Force $staging }
}
