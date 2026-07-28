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

if (-not (Get-Command java -ErrorAction SilentlyContinue)) {
    $JavaBin = Get-ChildItem "C:\Program Files\Eclipse Adoptium\jdk-17*\bin" `
        -Directory -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending |
        Select-Object -First 1 -ExpandProperty FullName
    if ($JavaBin) {
        $env:PATH = "$JavaBin;$env:PATH"
    }
}

Push-Location $ProjectRoot
try {
    & $UvExe run --no-sync streamlit run app.py --server.address localhost --server.port 8501
} finally {
    Pop-Location
}
