<#
.SYNOPSIS
    Builds VoidPT.exe - the standalone terminal control center
    (CLI + interactive TUI) for Windows.

.DESCRIPTION
    Packs the Python backend, worker scripts and the ANSI dashboard from
    src/ouc_cli.py into one console executable using PyInstaller. It does not
    need Node.js, pywebview, pythonnet or the Next.js interface: the CLI reuses
    the same AvatarControlApi backend as the desktop app.

.PARAMETER SkipPublish
    Build the executable in the staging folder without copying it to the
    project root or to the installed copy.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\build_cli.ps1
#>
[CmdletBinding()]
param(
    [switch]$SkipPublish
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
if (-not $Root) {
    if ($MyInvocation.MyCommand.Path) {
        $Root = Split-Path -Parent $MyInvocation.MyCommand.Path
    } else {
        $Root = (Get-Location).Path
    }
}
$SrcDir = Join-Path $Root "src"
if (-not (Test-Path (Join-Path $SrcDir "ouc_cli.py"))) {
    throw "src\ouc_cli.py was not found next to build_cli.ps1."
}
$SpecWork = Join-Path $env:TEMP "voidpt-cli-build"
$StageDir = Join-Path $SpecWork "dist"

. (Join-Path $Root "scripts\build_common.ps1")

if (Test-Path $SpecWork) { Remove-Item $SpecWork -Recurse -Force -ErrorAction SilentlyContinue }
New-Item -ItemType Directory -Force -Path $SpecWork, $StageDir | Out-Null

$PyInstaller = Get-Command pyinstaller.exe -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source
if (-not $PyInstaller) {
    throw "pyinstaller.exe not found in PATH. Install it with: python -m pip install pyinstaller"
}

$IconPath = Join-Path $SrcDir "assets\voidpt.ico"
if (-not (Test-Path $IconPath)) {
    $IconPath = Join-Path $SrcDir "assets\avatar.ico"
}

$VersionFile = Join-Path $SpecWork "version_cli.txt"
New-OucVersionFile -Path $VersionFile -ExeName "VoidPT.exe" `
    -Description "VoidPT - terminal control center (CLI + TUI)" `
    -ProductName "VoidPT" `
    -Company "limoonsdev" `
    -Version "4.0.0"

$Excludes = @(
    "torch", "torchvision", "ultralytics", "cv2", "numpy", "pandas", "scipy",
    "matplotlib", "scikit-learn", "sklearn", "sympy", "pyarrow", "polars",
    "streamlit", "selenium", "frida", "PIL", "yfinance", "sqlalchemy",
    "uvicorn", "starlette", "Flask", "altair", "plotly", "networkx",
    "webview", "pythonnet", "clr_loader", "tkinter", "bottle"
)

$HasPsutil = $false
try {
    & python -c "import psutil" *> $null
    if ($LASTEXITCODE -eq 0) { $HasPsutil = $true }
} catch {}

$ArgsList = @(
    "--noconfirm",
    "--clean",
    "--onefile",
    "--console",
    "--noupx",
    "--name", "VoidPT",
    "--icon", $IconPath,
    "--version-file", $VersionFile,
    "--distpath", $StageDir,
    "--workpath", (Join-Path $SpecWork "work"),
    "--specpath", $SpecWork,
    "--paths", $SrcDir,
    "--add-data", ((Join-Path $SrcDir "*.py") + ";src"),
    "--add-data", ($IconPath + ";src\assets"),
    "--hidden-import", "ouc_cli",
    "--hidden-import", "avatar_ui",
    "--hidden-import", "ouc_common",
    "--hidden-import", "ouc_firewall",
    "--hidden-import", "zen_proxy",
    "--hidden-import", "zen_lane",
    "--hidden-import", "warp_keeper",
    "--hidden-import", "zen_guard",
    "--hidden-import", "zen_hop",
    "--hidden-import", "doctor",
    "--hidden-import", "tor_manager",
    "--hidden-import", "proxy_chain",
    "--hidden-import", "clean_endpoint",
    "--hidden-import", "auto_resume",
    "--hidden-import", "background_app"
)
if ($HasPsutil) {
    $ArgsList += @("--hidden-import", "psutil")
}
foreach ($ex in $Excludes) {
    $ArgsList += @("--exclude-module", $ex)
}
$ArgsList += (Join-Path $SrcDir "ouc_cli.py")

Write-Host "Building VoidPT.exe (CLI + TUI)..." -ForegroundColor Cyan
& $PyInstaller @ArgsList
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller exited with code $LASTEXITCODE"
}

$BuiltExe = Join-Path $StageDir "VoidPT.exe"
if (-not (Test-Path $BuiltExe)) {
    throw "Expected output executable missing: $BuiltExe"
}

Invoke-OucCodeSign -Path $BuiltExe | Out-Null

if ($SkipPublish) {
    $SizeMB = [math]::Round((Get-Item $BuiltExe).Length / 1MB, 2)
    Write-Host "Built (not published): $BuiltExe ($SizeMB MB)" -ForegroundColor Green
    return
}

$OutExe = Join-Path $Root "VoidPT.exe"
Publish-OucExe -BuiltExe $BuiltExe -TargetExe $OutExe

# Replace the installed copy atomically when the app is installed.
$DestDir = Join-Path $env:LOCALAPPDATA "VoidPT"
if (Test-Path $DestDir) {
    Publish-OucExe -BuiltExe $BuiltExe -TargetExe (Join-Path $DestDir "bin\VoidPT.exe")
}
Remove-Item (Join-Path $Root "opencode-unlimited.exe") -Force -ErrorAction SilentlyContinue

Remove-Item $SpecWork -Recurse -Force -ErrorAction SilentlyContinue
$SizeMB = [math]::Round((Get-Item $OutExe).Length / 1MB, 2)
Write-Host "Built: $OutExe ($SizeMB MB)" -ForegroundColor Green
