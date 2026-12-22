<#
.SYNOPSIS
    Builds VoidPT-Desktop.exe — the optional single-file Windows desktop app.

.DESCRIPTION
    Compiles the Next.js control center (web/) into a static export, then packs
    it together with the Python backend and worker scripts into one executable
    using PyInstaller.

.PARAMETER SkipWeb
    Reuse the existing web/out build instead of rebuilding the interface.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
#>
[CmdletBinding()]
param(
    [switch]$SkipWeb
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
if (-not (Test-Path (Join-Path $SrcDir "avatar_ui.py"))) {
    $SrcDir = Join-Path $Root "windows"
}
$WebDir = Join-Path $Root "web"
$WebOut = Join-Path $WebDir "out"
$SpecWork = Join-Path $env:TEMP "voidpt-desktop-build"
$StageDir = Join-Path $SpecWork "dist"

. (Join-Path $Root "scripts\build_common.ps1")

function Invoke-WebBuild {
    if ($SkipWeb -and (Test-Path (Join-Path $WebOut "index.html"))) {
        Write-Host "Reusing existing web/out build." -ForegroundColor DarkGray
        return
    }
    if (-not (Test-Path $WebDir)) {
        throw "The web/ directory is missing. Restore the Next.js sources before building."
    }

    $Npm = (Get-Command npm.cmd -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source)
    if (-not $Npm) {
        $Npm = (Get-Command npm -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source)
    }
    if (-not $Npm) {
        throw "npm was not found in PATH. Install Node.js 20+ to build the interface."
    }

    Push-Location $WebDir
    try {
        if (-not (Test-Path (Join-Path $WebDir "node_modules"))) {
            if (Test-Path (Join-Path $WebDir "package-lock.json")) {
                Write-Host "Installing web dependencies (npm ci)..." -ForegroundColor Cyan
                & $Npm ci
            } else {
                Write-Host "Installing web dependencies (npm install)..." -ForegroundColor Cyan
                & $Npm install
            }
            if ($LASTEXITCODE -ne 0) { throw "npm install failed with exit code $LASTEXITCODE" }
        }
        Write-Host "Building the Next.js control center..." -ForegroundColor Cyan
        & $Npm run build
        if ($LASTEXITCODE -ne 0) { throw "npm run build failed with exit code $LASTEXITCODE" }
    } finally {
        Pop-Location
    }

    if (-not (Test-Path (Join-Path $WebOut "index.html"))) {
        throw "The web build did not produce web/out/index.html."
    }
}

Invoke-WebBuild

if (Test-Path $SpecWork) { Remove-Item $SpecWork -Recurse -Force -ErrorAction SilentlyContinue }
New-Item -ItemType Directory -Force -Path $SpecWork, $StageDir | Out-Null

$PyInstaller = Get-Command pyinstaller.exe -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source
if (-not $PyInstaller) {
    throw "pyinstaller.exe not found in PATH. Install it with: python -m pip install pyinstaller"
}

# Dynamically locate webview, pythonnet, and clr_loader packages
$WebviewDir = ((& python -c "import webview, os; print(os.path.dirname(webview.__file__))") | Select-Object -Last 1).Trim()
$PythonnetDir = ((& python -c "import pythonnet, os; print(os.path.dirname(pythonnet.__file__))") | Select-Object -Last 1).Trim()
$ClrLoaderDir = ((& python -c "import clr_loader, os; print(os.path.dirname(clr_loader.__file__))") | Select-Object -Last 1).Trim()

$WvHooks = Join-Path $WebviewDir "__pyinstaller"
$PnHooks = Join-Path $PythonnetDir "_pyinstaller"

$Excludes = @(
    "torch", "torchvision", "ultralytics", "cv2", "numpy", "pandas", "scipy",
    "matplotlib", "scikit-learn", "sklearn", "sympy", "pyarrow", "polars",
    "streamlit", "selenium", "frida", "PIL", "yfinance", "sqlalchemy",
    "uvicorn", "starlette", "Flask", "altair", "plotly", "networkx",
    "webview.platforms.android", "webview.platforms.gtk", "webview.platforms.qt", "webview.platforms.cocoa"
)

$IconPath = Join-Path $SrcDir "assets\voidpt.ico"
if (-not (Test-Path $IconPath)) {
    $IconPath = Join-Path $SrcDir "assets\avatar.ico"
}
$LegacyIcon = Join-Path $SrcDir "assets\avatar.ico"

$VersionFile = Join-Path $SpecWork "version_voidpt_desktop.txt"
New-OucVersionFile -Path $VersionFile -ExeName "VoidPT-Desktop.exe" `
    -Description "VoidPT Desktop - control center by limoonsdev" `
    -ProductName "VoidPT Desktop" `
    -Company "limoonsdev" `
    -Version "4.0.0"

$ArgsList = @(
    "--noconfirm",
    "--clean",
    "--onefile",
    "--windowed",
    "--noupx",
    "--name", "VoidPT-Desktop",
    "--icon", $IconPath,
    "--version-file", $VersionFile,
    "--distpath", $StageDir,
    "--workpath", (Join-Path $SpecWork "work"),
    "--specpath", $SpecWork,
    "--paths", $SrcDir,
    "--collect-all", "webview",
    "--collect-all", "pythonnet",
    "--collect-all", "clr_loader",
    "--add-data", ((Join-Path $WebOut "*") + ";web"),
    "--add-data", ((Join-Path $SrcDir "ui\index.html") + ";src\ui"),
    "--add-data", ((Join-Path $SrcDir "ui\index.html") + ";windows\ui"),
    "--add-data", ((Join-Path $SrcDir "ui\index.html") + ";ui"),
    "--add-data", ($IconPath + ";src\assets"),
    "--add-data", ($IconPath + ";assets"),
    "--add-data", ($LegacyIcon + ";src\assets"),
    "--add-data", ((Join-Path $SrcDir "*.py") + ";src"),
    "--add-data", ((Join-Path $SrcDir "*.py") + ";windows"),
    "--add-data", ((Join-Path $WebviewDir "lib") + ";webview\lib"),
    "--add-data", ((Join-Path $WebviewDir "js") + ";webview\js"),
    "--add-data", ((Join-Path $WebviewDir "lib\runtimes") + ";runtimes"),
    "--add-data", ((Join-Path $WebviewDir "lib\Microsoft.Web.WebView2.Core.dll") + ";."),
    "--add-data", ((Join-Path $WebviewDir "lib\Microsoft.Web.WebView2.WinForms.dll") + ";."),
    "--add-data", ((Join-Path $WebviewDir "lib\WebBrowserInterop.x64.dll") + ";."),
    "--add-data", ((Join-Path $WebviewDir "lib\runtimes\win-x64\native\WebView2Loader.dll") + ";."),
    "--hidden-import", "webview",
    "--hidden-import", "webview.platforms.winforms",
    "--hidden-import", "webview.platforms.edgechromium",
    "--hidden-import", "clr",
    "--hidden-import", "pythonnet",
    "--hidden-import", "clr_loader",
    "--hidden-import", "bottle",
    "--hidden-import", "psutil",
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
    "--hidden-import", "background_app",
    "--hidden-import", "ouc_cli"
)

if (Test-Path $WvHooks) {
    $ArgsList += @("--additional-hooks-dir", $WvHooks)
}
if (Test-Path $PnHooks) {
    $ArgsList += @("--additional-hooks-dir", $PnHooks)
}

foreach ($ex in $Excludes) {
    $ArgsList += @("--exclude-module", $ex)
}
$ArgsList += (Join-Path $SrcDir "avatar_ui.py")

Write-Host "Building VoidPT-Desktop.exe..." -ForegroundColor Cyan
& $PyInstaller @ArgsList
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller exited with code $LASTEXITCODE"
}

$BuiltExe = Join-Path $StageDir "VoidPT-Desktop.exe"
if (-not (Test-Path $BuiltExe)) {
    throw "Expected output executable missing: $BuiltExe"
}

Invoke-OucCodeSign -Path $BuiltExe | Out-Null

$OutExe = Join-Path $Root "VoidPT-Desktop.exe"
Publish-OucExe -BuiltExe $BuiltExe -TargetExe $OutExe

# Replace the installed copy atomically when the app is closed.
$DestDir = Join-Path $env:LOCALAPPDATA "VoidPT"
if (Test-Path $DestDir) {
    Publish-OucExe -BuiltExe $OutExe -TargetExe (Join-Path $DestDir "VoidPT-Desktop.exe")
}

Remove-Item $SpecWork -Recurse -Force -ErrorAction SilentlyContinue
$SizeMB = [math]::Round((Get-Item $OutExe).Length / 1MB, 2)
Write-Host "Built: $OutExe ($SizeMB MB)" -ForegroundColor Green
