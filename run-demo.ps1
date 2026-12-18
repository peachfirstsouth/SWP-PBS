<#
.SYNOPSIS
    Phantom Barber Shop (PBS V4.3) — All-in-One Demo Launcher
    Starts Backend (.NET 8) + Swagger + Frontend (Vite) + Cloudflare Turnstile Demo + PayOS Demo Webhook Console.
.USAGE
    .\run-demo.ps1                  # Run with Cloudflare Turnstile Always-Pass visible widget + PayOS Dev Mode
    .\run-demo.ps1 -NoBrowser       # Do not auto-open browser tabs
    .\run-demo.ps1 -OfflineTurnstile # Disable Turnstile widget (for 100% offline demo without internet)
#>
param(
    [switch]$NoBrowser,
    [switch]$OfflineTurnstile
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$BeProj = Join-Path $Root "pbs-be\Pbs.Api\Pbs.Api.csproj"
$FeDir  = Join-Path $Root "pbs-fe"
$LogDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$BeLogOut = Join-Path $LogDir "demo-be.out.log"
$BeLogErr = Join-Path $LogDir "demo-be.err.log"
$FeLogOut = Join-Path $LogDir "demo-fe.out.log"
$FeLogErr = Join-Path $LogDir "demo-fe.err.log"

$BackendUrl  = "http://localhost:5000"
$SwaggerUrl  = "http://localhost:5000/swagger"
$FrontendUrl = "http://localhost:5173"

# Official Cloudflare Turnstile Always-Pass visible test keys (works on localhost with internet)
$TurnstileSiteKey   = if ($OfflineTurnstile) { "" } else { "1x00000000000000000000AA" }
$TurnstileSecretKey = if ($OfflineTurnstile) { "" } else { "1x0000000000000000000000000000000AA" }
$PayosDevKey        = "dev-checksum-key"

function Get-HmacSha256Hex([string]$Payload, [string]$Secret) {
    $hmac = New-Object System.Security.Cryptography.HMACSHA256
    $hmac.Key = [System.Text.Encoding]::UTF8.GetBytes($Secret)
    $hash = $hmac.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($Payload))
    return ([System.BitConverter]::ToString($hash) -replace '-', '').ToLowerInvariant()
}

function Send-PayosWebhook([long]$OrderCode, [int]$Amount, [string]$SignatureOverride = "") {
    $raw = "amount=$Amount&orderCode=$OrderCode"
    $sig = if ($SignatureOverride) { $SignatureOverride } else { Get-HmacSha256Hex -Payload $raw -Secret $PayosDevKey }
    $body = @{
        code      = "00"
        desc      = "success"
        success   = $true
        data      = @{
            orderCode = $OrderCode
            amount    = $Amount
        }
        signature = $sig
    } | ConvertTo-Json -Depth 5

    try {
        $resp = Invoke-RestMethod -Uri "$BackendUrl/api/v1/payments/webhooks/payos" -Method Post -ContentType "application/json" -Body $body -TimeoutSec 15
        Write-Host "[OK 200] Webhook accepted:" -ForegroundColor Green
        Write-Host ($resp | ConvertTo-Json -Compress) -ForegroundColor Gray
    } catch {
        $status = $_.Exception.Response.StatusCode.value__
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $errBody = $reader.ReadToEnd()
        Write-Host "[HTTP $status] $errBody" -ForegroundColor Yellow
    }
}

function Wait-ForPort([int]$Port, [string]$Label, [int]$TimeoutSec = 45) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        try {
            $tcp = New-Object System.Net.Sockets.TcpClient
            $iar = $tcp.BeginConnect("127.0.0.1", $Port, $null, $null)
            if ($iar.AsyncWaitHandle.WaitOne(300, $false) -and $tcp.Connected) {
                $tcp.Close()
                Write-Host "  [READY] $Label (port $Port)" -ForegroundColor Green
                return $true
            }
            $tcp.Close()
        } catch {}
        Start-Sleep -Milliseconds 500
    }
    Write-Host "  [TIMEOUT] $Label did not open port $Port within ${TimeoutSec}s." -ForegroundColor Red
    return $false
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  PHANTOM BARBER SHOP (PBS V4.3) — ALL-IN-ONE DEMO LAUNCHER" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Ensure Frontend dependencies installed
if (-not (Test-Path (Join-Path $FeDir "node_modules"))) {
    Write-Host "[1/3] Installing frontend dependencies (npm ci)..." -ForegroundColor Yellow
    Push-Location $FeDir
    npm ci
    Pop-Location
}

# Build backend once cleanly so startup is fast
Write-Host "[1/3] Building Backend (Pbs.Api)..." -ForegroundColor Yellow
dotnet build $BeProj --nologo -v minimal
if ($LASTEXITCODE -ne 0) { throw "Backend build failed." }

# Prepare environment for child processes
$env:ASPNETCORE_ENVIRONMENT = "Development"
$env:ASPNETCORE_URLS        = $BackendUrl
$env:Turnstile__SecretKey   = $TurnstileSecretKey
$env:PayOS__ClientId        = ""
$env:PayOS__ApiKey          = ""
$env:PayOS__ChecksumKey     = ""
$env:VITE_TURNSTILE_SITE_KEY = $TurnstileSiteKey

Write-Host "[2/3] Starting Backend ($BackendUrl) & Frontend ($FrontendUrl)..." -ForegroundColor Yellow
$beProc = Start-Process -FilePath "dotnet" `
    -ArgumentList "run --project `"$BeProj`" --no-build --urls $BackendUrl" `
    -WorkingDirectory $Root `
    -RedirectStandardOutput $BeLogOut `
    -RedirectStandardError  $BeLogErr `
    -WindowStyle Hidden -PassThru

$feProc = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c npm run dev -- --port 5173" `
    -WorkingDirectory $FeDir `
    -RedirectStandardOutput $FeLogOut `
    -RedirectStandardError  $FeLogErr `
    -WindowStyle Hidden -PassThru

try {
    $beOk = Wait-ForPort -Port 5000 -Label "Backend API + Swagger" -TimeoutSec 45
    $feOk = Wait-ForPort -Port 5173 -Label "Frontend Vite SPA"     -TimeoutSec 45

    if (-not $beOk) {
        Write-Host "Backend log tail ($BeLogErr):" -ForegroundColor Red
        Get-Content $BeLogErr -Tail 20 -ErrorAction SilentlyContinue
        throw "Backend failed to start."
    }

    if (-not $NoBrowser) {
        Start-Process $FrontendUrl
        Start-Process $SwaggerUrl
    }

    Write-Host ""
    Write-Host "[3/3] DEMO ENVIRONMENT READY!" -ForegroundColor Green
    Write-Host "  Frontend  : $FrontendUrl"
    Write-Host "  Backend   : $BackendUrl"
    Write-Host "  Swagger   : $SwaggerUrl"
    Write-Host "  Turnstile : $(if ($OfflineTurnstile) { 'OFF (Offline mode)' } else { 'ON (Cloudflare Always-Pass Test Widget)' })"
    Write-Host "  PayOS     : DEV MODE (Mock QR + HMAC Webhook key = '$PayosDevKey')"
    Write-Host "  Logs      : $LogDir"
    Write-Host ""
    Write-Host "  Demo Accounts (Password: Admin@123):" -ForegroundColor Cyan
    Write-Host "    Admin          : 0900000001"
    Write-Host "    Branch Manager : 0900000011 (Quan 1) | 0900000012 (Thao Dien)"
    Write-Host "    Staff          : 0900000021 (Quan 1) | 0900000023 (Thao Dien)"
    Write-Host "    Barber         : 0900000101 (Master Quan 1)"
    Write-Host "    Customer       : 0900100001 (Regular) | 0900100007 (Blocked)"
    Write-Host ""

    while ($true) {
        Write-Host "------------------------------------------------------------" -ForegroundColor DarkGray
        Write-Host "  [1] Simulate PayOS PAID Webhook (200 OK -> completes order)"
        Write-Host "  [2] Simulate PayOS WRONG AMOUNT (409 PAYOS_AMOUNT_MISMATCH)"
        Write-Host "  [3] Simulate PayOS BAD SIGNATURE (401 INVALID_WEBHOOK_SIGNATURE)"
        Write-Host "  [4] Open Frontend & Swagger in Browser"
        Write-Host "  [Q] Stop Backend + Frontend and Exit"
        $choice = Read-Host "Select action"

        switch ($choice.Trim().ToUpperInvariant()) {
            "1" {
                $oc  = [long](Read-Host "  Enter PayOS orderCode (from QR modal)")
                $amt = [int](Read-Host  "  Enter exact amount (VND, e.g. 220000)")
                Send-PayosWebhook -OrderCode $oc -Amount $amt
            }
            "2" {
                $oc = [long](Read-Host "  Enter PayOS orderCode (from QR modal)")
                Send-PayosWebhook -OrderCode $oc -Amount 1000
            }
            "3" {
                $oc  = [long](Read-Host "  Enter PayOS orderCode (from QR modal)")
                $amt = [int](Read-Host  "  Enter amount (VND)")
                Send-PayosWebhook -OrderCode $oc -Amount $amt -SignatureOverride "invalid_signature_demo_0000"
            }
            "4" {
                Start-Process $FrontendUrl
                Start-Process $SwaggerUrl
            }
            "Q" { break }
            default { Write-Host "  Unknown option." -ForegroundColor Yellow }
        }
        if ($choice.Trim().ToUpperInvariant() -eq "Q") { break }
    }
}
finally {
    Write-Host "`nStopping Backend and Frontend..." -ForegroundColor Yellow
    if ($beProc -and -not $beProc.HasExited) {
        Stop-Process -Id $beProc.Id -Force -ErrorAction SilentlyContinue
    }
    if ($feProc -and -not $feProc.HasExited) {
        cmd.exe /c "taskkill /PID $($feProc.Id) /T /F" 2>&1 | Out-Null
    }
    Write-Host "All demo processes stopped." -ForegroundColor Green
}
