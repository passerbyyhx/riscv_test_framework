$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path $python)) {
    if ($args -contains 'setup-plan') {
        # Planning is read-only, including when the core environment is absent.
        $planningPython = Join-Path $PSScriptRoot '.web-venv/Scripts/python.exe'
        if (-not (Test-Path $planningPython)) {
            $command = Get-Command python3, python -CommandType Application -ErrorAction SilentlyContinue |
                Where-Object { $_.Source -notlike '*WindowsApps*' } | Select-Object -First 1
            if ($command) { $planningPython = $command.Source }
            else { throw 'setup-plan requires an existing Python 3.11+ interpreter; no environment was created.' }
        }
        & $planningPython -B -S -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 2)'
        if ($LASTEXITCODE -ne 0) { throw 'setup-plan requires an existing Python 3.11+ interpreter; no environment was created.' }
        & $planningPython -B (Join-Path $PSScriptRoot 'riscv_test.py') @args
        exit $LASTEXITCODE
    }
    & (Join-Path $PSScriptRoot 'setup.ps1')
}
& $python -B (Join-Path $PSScriptRoot 'riscv_test.py') @args
exit $LASTEXITCODE
