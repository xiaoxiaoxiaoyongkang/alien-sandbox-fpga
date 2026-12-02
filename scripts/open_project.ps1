$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$localBuild=Join-Path $projectRoot 'build/local_build.json'
if (Test-Path -LiteralPath $localBuild) {
    $builtStage=(Get-Content -LiteralPath $localBuild -Raw | ConvertFrom-Json).stage
    if ($builtStage -and (Test-Path -LiteralPath (Join-Path $builtStage 'vivado/alien_sandbox.xpr'))) { $projectRoot=$builtStage }
}
$vivadoCommand=$env:VIVADO_BAT
if (-not $vivadoCommand) {
    $found=Get-Command vivado.bat -ErrorAction SilentlyContinue
    if ($found) { $vivadoCommand=$found.Source }
    elseif (Test-Path -LiteralPath 'D:/vivado/2023.2/bin/vivado.bat') { $vivadoCommand='D:/vivado/2023.2/bin/vivado.bat' }
    else { throw 'Set VIVADO_BAT to the Vivado 2023.2 bin/vivado.bat path.' }
}
Push-Location $projectRoot
try { & $vivadoCommand -mode gui -source (Join-Path $projectRoot 'scripts/open_project.tcl') }
finally { Pop-Location }
