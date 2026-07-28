param(
    [switch]$WithHybrid
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot

$UvCommand = Get-Command uv -ErrorAction SilentlyContinue
if ($null -eq $UvCommand) {
    $UvExe = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\astral-sh.uv*\uv.exe" `
        -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty FullName
} else {
    $UvExe = $UvCommand.Source
}
if (-not (Test-Path $UvExe)) {
    throw "uv is required. Run: winget install -e --id astral-sh.uv"
}

Push-Location $ProjectRoot
try {
    if ($WithHybrid) {
        & $UvExe sync --extra hybrid
    } else {
        & $UvExe sync
    }
    & $UvExe pip check
} finally {
    Pop-Location
}

Write-Host ""
Write-Host "Setup complete. Run .\scripts\run.ps1 to start the app." -ForegroundColor Green
