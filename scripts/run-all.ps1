param(
  [switch]$SkipDocker,
  [switch]$NoCache,
  [switch]$DownAfter,
  [switch]$Clean
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$LogDir = Join-Path $RootDir ".logs"
$FrontendPortFixed = "5150"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$LogFile = Join-Path $LogDir ("run-all-{0}.log" -f (Get-Date -Format "yyyyMMdd-HHmmss"))

function Write-Step([string]$Name) {
  Write-Host ""
  Write-Host "================================================================"
  Write-Host "[STEP] $Name"
  Write-Host "================================================================"
}

function Require-Command([string]$Name) {
  if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
    throw "Required command not found: $Name"
  }
}

function Invoke-Logged([scriptblock]$Block) {
  & $Block 2>&1 | Tee-Object -FilePath $LogFile -Append
  if ($LASTEXITCODE -ne 0) {
    throw "Command failed with exit code $LASTEXITCODE"
  }
}

function Test-HttpReady([string]$Name, [string]$Url, [int]$Attempts = 45, [int]$DelaySeconds = 2) {
  Write-Host "[INFO] Waiting for $Name at $Url"
  for ($i = 1; $i -le $Attempts; $i++) {
    try {
      $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
      if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
        Write-Host "[OK] $Name is reachable"
        return
      }
    } catch {
      Write-Host "[INFO] $Name not ready yet ($i/$Attempts)"
      Start-Sleep -Seconds $DelaySeconds
    }
  }
  throw "$Name did not become healthy: $Url"
}

function Resolve-FrontendPort {
  if ($env:SQA_WEB_PORT -and $env:SQA_WEB_PORT -ne $FrontendPortFixed) {
    Write-Host "[INFO] SQA_WEB_PORT is fixed for this project. Overriding SQA_WEB_PORT=$($env:SQA_WEB_PORT) to $FrontendPortFixed"
  }
  $env:SQA_WEB_PORT = $FrontendPortFixed
}

function Stop-DockerContainersOnPort([string]$Port) {
  $containers = docker ps --format "{{.ID}}`t{{.Ports}}" |
    Where-Object { $_ -match ":$Port->" } |
    ForEach-Object { ($_ -split "`t")[0] } |
    Where-Object { $_ }

  if ($containers) {
    Write-Host "[INFO] Stopping Docker containers using port $Port: $($containers -join ' ')"
    docker stop $containers | Tee-Object -FilePath $LogFile -Append | Out-Null
  }
}

function Stop-LocalProcessesOnPort([string]$Port) {
  try {
    $connections = Get-NetTCPConnection -LocalPort ([int]$Port) -State Listen -ErrorAction SilentlyContinue
    if (-not $connections) { return }
    $pids = $connections | Select-Object -ExpandProperty OwningProcess -Unique
    if ($pids) {
      Write-Host "[INFO] Stopping local processes using port $Port: $($pids -join ' ')"
      Stop-Process -Id $pids -Force -ErrorAction SilentlyContinue
    }
  } catch {
    Write-Host "[INFO] Could not inspect local processes on port $Port: $($_.Exception.Message)"
  }
}

function Ensure-FrontendPortAvailable([string]$Port) {
  $isBusy = docker ps --format "{{.Ports}}" | Select-String -SimpleMatch ":$Port->"
  if ($isBusy) {
    Write-Host "[INFO] Port $Port is in use by Docker. Cleaning existing bindings before start."
    Stop-DockerContainersOnPort $Port
  }

  Stop-LocalProcessesOnPort $Port
}

try {
  Write-Step "Prerequisite check"
  Require-Command python
  Require-Command npm
  Require-Command node
  Invoke-Logged { python --version }
  Invoke-Logged { node --version }
  Invoke-Logged { npm --version }

  if ($Clean) {
    Write-Step "Clean generated artifacts"
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue (Join-Path $BackendDir ".venv")
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue (Join-Path $FrontendDir "node_modules")
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue (Join-Path $FrontendDir "dist")
    Get-ChildItem -Path $RootDir -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
    Write-Host "[OK] Clean complete"
  }

  Write-Step "Backend dependency install"
  Push-Location $BackendDir
  if (-not (Test-Path ".venv")) {
    Invoke-Logged { python -m venv .venv }
  }
  $VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
  Invoke-Logged { & $VenvPython -m pip install --upgrade pip }
  Invoke-Logged { & $VenvPython -m pip install -r requirements.txt }

  Write-Step "Backend compile"
  Invoke-Logged { & $VenvPython -m compileall app tests }

  Write-Step "Backend tests"
  Invoke-Logged { & $VenvPython -m pytest -q }
  Pop-Location

  Write-Step "Frontend dependency install"
  Push-Location $FrontendDir
  Invoke-Logged { npm ci }

  Write-Step "Frontend typecheck"
  Invoke-Logged { npm run typecheck }

  Write-Step "Frontend production build"
  Invoke-Logged { npm run build }
  Pop-Location

  if (-not $SkipDocker) {
    Write-Step "Docker prerequisite check"
    Require-Command docker
    Invoke-Logged { docker --version }
    Invoke-Logged { docker compose version }
    Resolve-FrontendPort
    Ensure-FrontendPortAvailable $env:SQA_WEB_PORT

    Push-Location $RootDir
    if ($Clean) {
      docker compose down --remove-orphans | Tee-Object -FilePath $LogFile -Append
    }

    Write-Step "Docker compose build"
    if ($NoCache) {
      Invoke-Logged { docker compose build --no-cache }
    } else {
      Invoke-Logged { docker compose build }
    }

    Write-Step "Docker compose up"
    Invoke-Logged { docker compose up -d }

    Write-Step "Docker health checks"
    Test-HttpReady "backend API" "http://localhost:8000/api/health"
    $webPort = if ($env:SQA_WEB_PORT) { $env:SQA_WEB_PORT } else { $FrontendPortFixed }
    $frontendUrl = if ($env:FRONTEND_URL) { $env:FRONTEND_URL } else { "http://localhost:$webPort" }
    Test-HttpReady "frontend web" $frontendUrl

    Write-Host "[OK] Docker services are running"
    Write-Host "[INFO] Frontend: $frontendUrl"
    Write-Host "[INFO] Backend:  http://localhost:8000/api/health"
    Write-Host "[INFO] API docs: http://localhost:8000/docs"

    if ($DownAfter) {
      Write-Step "Docker compose down"
      Invoke-Logged { docker compose down --remove-orphans }
    }
    Pop-Location
  } else {
    Write-Host "[INFO] Docker stages skipped by -SkipDocker"
  }

  Write-Host ""
  Write-Host "[PASS] Full pipeline completed successfully"
  Write-Host "[INFO] Log file: $LogFile"
} catch {
  Write-Host ""
  Write-Host "[FAIL] Pipeline failed: $($_.Exception.Message)"
  Write-Host "[INFO] Log file: $LogFile"
  exit 1
}
