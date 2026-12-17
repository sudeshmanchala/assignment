$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

$env:USER_SERVICE_URL = "http://127.0.0.1:8002"
$env:CATALOG_SERVICE_URL = "http://127.0.0.1:8004"
$env:HISTORY_SERVICE_URL = "http://127.0.0.1:8007"
$env:PAYMENT_SERVICE_URL = "http://127.0.0.1:8009"
$env:NOTIFICATION_SERVICE_URL = "http://127.0.0.1:8012"

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    $py = "python"
}

$svcs = @(
    @("auth-service", 8001),
    @("user-service", 8002),
    @("profile-service", 8003),
    @("catalog-service", 8004),
    @("search-service", 8005),
    @("watchlist-service", 8006),
    @("history-service", 8007),
    @("subscription-service", 8008),
    @("payment-service", 8009),
    @("recommendation-service", 8010),
    @("review-service", 8011),
    @("notification-service", 8012)
)

$pids = @()
foreach ($s in $svcs) {
    $name = $s[0]
    $port = $s[1]
    $workdir = Join-Path $root "services\$name"
    $proc = Start-Process -FilePath $py `
        -ArgumentList "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "$port" `
        -WorkingDirectory $workdir `
        -WindowStyle Hidden `
        -PassThru
    $pids += $proc.Id
    Write-Host "Started $name on http://127.0.0.1:$port/docs (PID $($proc.Id))"
}

$proc = Start-Process -FilePath $py `
    -ArgumentList "-m", "http.server", "8000", "--bind", "127.0.0.1", "-d", (Join-Path $root "frontend") `
    -WindowStyle Hidden `
    -PassThru
$pids += $proc.Id
Write-Host "Started StreamFlix Web UI on http://127.0.0.1:8000 (PID $($proc.Id))"

$pids | Set-Content (Join-Path $root ".local-pids")
Write-Host "`nAll 12 services + Web UI started. Run .\stop-local.ps1 to stop them."
