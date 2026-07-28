param(
    [int]$Port = 5002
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
    & $UvExe run --no-sync opendataloader-pdf-hybrid --port $Port --force-ocr --ocr-lang "ko,en"
} finally {
    Pop-Location
}
