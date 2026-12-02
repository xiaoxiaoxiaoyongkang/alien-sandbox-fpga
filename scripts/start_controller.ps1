param([string]$Port,[switch]$List,[switch]$SelfTest,[switch]$Probe)
$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$runtimePython=Join-Path $projectRoot '.runtime_env/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $runtimePython)) {
    if (Get-Command py -ErrorAction SilentlyContinue) { & py -3 -m venv (Join-Path $projectRoot '.runtime_env') }
    elseif (Get-Command python -ErrorAction SilentlyContinue) { & python -m venv (Join-Path $projectRoot '.runtime_env') }
    else { throw 'Install Windows CPython 3.10 or newer with tkinter, then run this launcher again.' }
    if ($LASTEXITCODE -ne 0) { throw 'Failed to create isolated Python environment.' }
}
& $runtimePython -m pip install --disable-pip-version-check --no-index --find-links (Join-Path $projectRoot 'vendor/wheels') --require-hashes -r (Join-Path $projectRoot 'requirements-runtime.lock')
if ($LASTEXITCODE -ne 0) { throw 'Offline dependency installation failed.' }
$controllerPath=Join-Path $projectRoot 'tools/controller.py'
if ($SelfTest) { & $runtimePython $controllerPath --self-test;exit $LASTEXITCODE }
if ($List) { & $runtimePython $controllerPath --list;exit $LASTEXITCODE }
if ($Port -and $Port -notmatch '^COM[0-9]+$') { throw 'Expected an explicit COM port name.' }
if ($Probe) {
    if (-not $Port) { throw 'Use -Probe -Port COM26 with the actual COM port, or choose a port in the GUI.' }
    $recordPath=Join-Path $projectRoot 'board_uart_probe.json'
    & $runtimePython $controllerPath --port $Port --probe --count 256 --report $recordPath
} elseif ($Port) { & $runtimePython $controllerPath --port $Port }
else { & $runtimePython $controllerPath }
exit $LASTEXITCODE
