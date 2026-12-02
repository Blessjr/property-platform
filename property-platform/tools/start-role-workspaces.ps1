param(
    [ValidateRange(1, 65535)]
    [int]$Port = 8000,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$python = Join-Path $projectRoot "venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = Join-Path $projectRoot ".venv\Scripts\python.exe"
}
if (-not (Test-Path $python)) {
    throw "Python environment not found. Create venv or .venv in the project folder first."
}

$workspaces = @(
    @{ Name = "Client"; Path = "client" },
    @{ Name = "Owner"; Path = "owner" },
    @{ Name = "Website Admin"; Path = "admin" },
    @{ Name = "Superadmin"; Path = "django-admin/login" }
)
$serverProcess = $null
$env:DJANGO_SETTINGS_MODULE = "config.settings.dev"

try {
    $serverAddress = "127.0.0.1:{0}" -f $Port
    $serverProcess = Start-Process -FilePath $python `
        -ArgumentList @("manage.py", "runserver", $serverAddress, "--noreload") `
        -WorkingDirectory $projectRoot `
        -PassThru
    $readinessUrl = "http://127.0.0.1:{0}/" -f $Port

    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $readinessUrl -TimeoutSec 2
            if ($response.StatusCode -eq 200) {
                $ready = $true
                break
            }
        }
        catch {
            Start-Sleep -Seconds 1
        }
    }
    if (-not $ready) {
        throw "The PropertyHub development server did not start at $readinessUrl"
    }

    foreach ($workspace in $workspaces) {
        $workspace.Url = "http://127.0.0.1:{0}/{1}/" -f $Port, $workspace.Path
    }

    if (-not $NoBrowser) {
        foreach ($workspace in $workspaces) {
            Start-Process $workspace.Url
        }
    }

    Write-Output "Client, Owner, Website Admin, and Superadmin login pages are ready on the same host."
    $workspaces | ForEach-Object { Write-Output ("{0}: {1}" -f $_.Name, $_.Url) }
    Write-Output "Close the Django server window when you are finished."
}
catch {
    if ($serverProcess -and (Get-Process -Id $serverProcess.Id -ErrorAction SilentlyContinue)) {
        Stop-Process -Id $serverProcess.Id
    }
    throw
}
