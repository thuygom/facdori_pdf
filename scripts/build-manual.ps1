param(
    [string]$Tectonic = "tectonic"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Source = Join-Path $ProjectRoot "docs\user-manual.tex"
$Output = Join-Path $ProjectRoot "output\pdf"
$FontTemp = Join-Path $ProjectRoot "tmp\pdfs\manual-fonts"

if (-not (Get-Command $Tectonic -ErrorAction SilentlyContinue)) {
    $LocalTectonic = Join-Path $ProjectRoot "tmp\pdfs\tectonic\bin\tectonic.exe"
    if (Test-Path $LocalTectonic) {
        $Tectonic = $LocalTectonic
    } else {
        throw "Tectonic was not found. Install Tectonic or pass -Tectonic <path>."
    }
}

New-Item -ItemType Directory -Force $Output | Out-Null
New-Item -ItemType Directory -Force $FontTemp | Out-Null
Copy-Item -LiteralPath "C:\Windows\Fonts\malgun.ttf" -Destination $FontTemp -Force
Copy-Item -LiteralPath "C:\Windows\Fonts\malgunbd.ttf" -Destination $FontTemp -Force
Copy-Item -LiteralPath "C:\Windows\Fonts\consola.ttf" -Destination $FontTemp -Force
Copy-Item -LiteralPath "C:\Windows\Fonts\consolab.ttf" -Destination $FontTemp -Force

try {
    Push-Location $ProjectRoot
    try {
        & $Tectonic -X compile $Source --outdir $Output
        if ($LASTEXITCODE -ne 0) {
            throw "Manual compilation failed with exit code $LASTEXITCODE."
        }
    } finally {
        Pop-Location
    }
} finally {
    if (Test-Path -LiteralPath $FontTemp) {
        [System.IO.Directory]::Delete($FontTemp, $true)
    }
}

Write-Host "Manual created: $Output\user-manual.pdf" -ForegroundColor Green
