#Requires -Version 7.0
<#
.SYNOPSIS
    Build EKKO as a single self-contained Windows EXE (onefile).
.DESCRIPTION
    1. Builds the frontend (bun run build)
    2. Runs PyInstaller via the ekko.spec file
    3. Smoke-tests the resulting executable
.PARAMETER SkipFrontend
    Use an existing frontend production build.
.PARAMETER PyInstallerDebug
    Enable verbose PyInstaller build logging.
.PARAMETER SmokeTimeoutSeconds
    Maximum wait for a cold executable to become healthy (default: 300 seconds).
.EXAMPLE
    task build:exe
#>
[CmdletBinding()]
param(
    [switch]$SkipFrontend,
    [switch]$PyInstallerDebug,
    [ValidateRange(1, 300)]
    [int]$SmokeTimeoutSeconds = 300
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)  # 2 levels up: scripts -> backend -> root

Write-Host "=== EKKO EXE Build ===" -ForegroundColor Cyan

# ── Frontend ──────────────────────────────────────────────
if (-not $SkipFrontend) {
    Write-Host "`n>> Building frontend..." -ForegroundColor Yellow
    Push-Location "$Root\frontend"
    try {
        bun run build
        if ($LASTEXITCODE -ne 0) {
            throw "Frontend build failed with exit code $LASTEXITCODE"
        }
    } finally {
        Pop-Location
    }
    Write-Host "   Frontend built -> frontend/dist/" -ForegroundColor Green
} else {
    Write-Host "`n>> Skipping frontend build" -ForegroundColor DarkGray
}

# ── Clean previous build ─────────────────────────────────
$distDir = "$Root\backend\dist"
$exePath = "$distDir\ekko.exe"
if (Test-Path $distDir) {
    Write-Host "`n>> Cleaning previous build..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force $distDir
}

# ── PyInstaller ───────────────────────────────────────────
Write-Host "`n>> Running PyInstaller..." -ForegroundColor Yellow
Push-Location "$Root\backend"
try {
    $pyiArgs = @(
        "run",
        "--locked",
        "--no-sync",
        "pyinstaller",
        "--noconfirm",
        "--distpath=$distDir",
        "--workpath=$Root\backend\build"
    )
    if ($PyInstallerDebug) {
        $pyiArgs += "--log-level=DEBUG"
    }
    $pyiArgs += "$Root\backend\ekko.spec"

    uv @pyiArgs
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE"
    }
} finally {
    Pop-Location
}

# ── Verify ────────────────────────────────────────────────
if (-not (Test-Path $exePath)) {
    throw "EXE not found at $exePath"
}

Write-Host "`n>> Build successful: $exePath" -ForegroundColor Green
Write-Host "   Size: $([math]::Round((Get-Item $exePath).Length / 1MB, 1)) MB" -ForegroundColor Green

Write-Host "`n>> Smoke-testing executable..." -ForegroundColor Yellow
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
$listener.Start()
$smokePort = ([System.Net.IPEndPoint]$listener.LocalEndpoint).Port
$listener.Stop()

$stdoutPath = Join-Path $env:TEMP "ekko-exe-smoke-stdout-$PID.log"
$stderrPath = Join-Path $env:TEMP "ekko-exe-smoke-stderr-$PID.log"
$smokeDirectory = Join-Path $env:TEMP "ekko-exe-smoke-$PID"
New-Item -ItemType Directory -Path $smokeDirectory -ErrorAction Stop | Out-Null
$previousEnvironment = @{
    EKKO_AUDIO__DISABLED = $env:EKKO_AUDIO__DISABLED
    EKKO_SERVER__HOST = $env:EKKO_SERVER__HOST
    EKKO_SERVER__PORT = $env:EKKO_SERVER__PORT
    EKKO_SERVER__OPEN_BROWSER = $env:EKKO_SERVER__OPEN_BROWSER
    EKKO_LOG_TO_FILE = $env:EKKO_LOG_TO_FILE
    EKKO_PROMPTS__SOURCE = $env:EKKO_PROMPTS__SOURCE
    LOCALAPPDATA = $env:LOCALAPPDATA
    PYTHONUTF8 = $env:PYTHONUTF8
}
$launches = @()

try {
    $env:EKKO_AUDIO__DISABLED = "true"
    $env:EKKO_SERVER__HOST = "127.0.0.1"
    $env:EKKO_SERVER__PORT = "$smokePort"
    $env:EKKO_SERVER__OPEN_BROWSER = "false"
    $env:EKKO_LOG_TO_FILE = "false"
    $env:EKKO_PROMPTS__SOURCE = "filesystem"
    $env:LOCALAPPDATA = $smokeDirectory
    $env:PYTHONUTF8 = "1"

    # Two simultaneous cold launches race for the port: exactly one must serve.
    $launches = foreach ($suffix in "", ".second") {
        Start-Process `
            -FilePath $exePath `
            -WorkingDirectory $smokeDirectory `
            -PassThru `
            -RedirectStandardOutput "$stdoutPath$suffix" `
            -RedirectStandardError "$stderrPath$suffix"
    }

    $deadline = [DateTime]::UtcNow.AddSeconds($SmokeTimeoutSeconds)
    $healthResponse = $null
    while ([DateTime]::UtcNow -lt $deadline) {
        if (@($launches | Where-Object { -not $_.HasExited }).Count -eq 0) {
            throw "Both launches exited before becoming healthy"
        }

        try {
            $healthResponse = Invoke-WebRequest `
                -Uri "http://127.0.0.1:$smokePort/health" `
                -UseBasicParsing `
                -TimeoutSec 2
            break
        } catch {
            [System.Threading.Thread]::Sleep(250)
        }
    }

    if ($null -eq $healthResponse -or $healthResponse.StatusCode -ne 200) {
        throw "Executable did not become healthy within $SmokeTimeoutSeconds seconds"
    }
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:$smokePort/health" -TimeoutSec 5
    if (-not $health.ok) {
        throw "Executable health check reported unhealthy dependencies"
    }
    $catalog = Invoke-RestMethod `
        -Uri "http://127.0.0.1:$smokePort/prompts?include_content=true" `
        -TimeoutSec 5
    if ($catalog.prompts.Count -eq 0 -or @($catalog.prompts | Where-Object { -not $_.content }).Count -gt 0) {
        throw "Bundled prompt templates are missing"
    }

    $frontendResponse = Invoke-WebRequest `
        -Uri "http://127.0.0.1:$smokePort/" `
        -UseBasicParsing `
        -TimeoutSec 5
    if ($frontendResponse.StatusCode -ne 200) {
        throw "Bundled frontend returned HTTP $($frontendResponse.StatusCode)"
    }

    $reused = @($launches | Where-Object { $_.WaitForExit(5000) })
    $serving = @($launches | Where-Object { -not $_.HasExited })
    if ($serving.Count -ne 1 -or $reused.Count -ne 1 -or $reused[0].ExitCode -ne 0) {
        throw "Expected one serving instance and one clean reuse, got $($serving.Count) serving"
    }

    Write-Host "   Health, bundled prompts, frontend, and single-instance reuse verified" -ForegroundColor Green
} catch {
    Write-Error -ErrorRecord $_ -ErrorAction Continue
    foreach ($logPath in $stdoutPath, $stderrPath, "$stdoutPath.second", "$stderrPath.second") {
        if (Test-Path $logPath) {
            Write-Host "`n--- $(Split-Path -Leaf $logPath) ---" -ForegroundColor DarkYellow
            Get-Content $logPath
        }
    }
    throw
} finally {
    foreach ($launch in $launches) {
        if (-not $launch.HasExited) {
            # A onefile bootloader can exit before its Python child's cwd is released.
            $children = Get-CimInstance Win32_Process -Filter "ParentProcessId = $($launch.Id)"
            foreach ($child in $children) {
                $childProcess = Get-Process -Id $child.ProcessId -ErrorAction SilentlyContinue
                if ($null -ne $childProcess -and -not $childProcess.HasExited) {
                    Stop-Process -Id $childProcess.Id -Force
                    $childProcess.WaitForExit()
                }
            }
            if (-not $launch.WaitForExit(5000)) {
                Stop-Process -Id $launch.Id -Force
                $launch.WaitForExit()
            }
        }
    }
    foreach ($name in $previousEnvironment.Keys) {
        [System.Environment]::SetEnvironmentVariable($name, $previousEnvironment[$name], "Process")
    }
    Remove-Item $stdoutPath, $stderrPath, "$stdoutPath.second", "$stderrPath.second" -Force -ErrorAction SilentlyContinue
    Remove-Item $smokeDirectory -Recurse -Force
}

Write-Host "`n=== Done ===" -ForegroundColor Cyan
