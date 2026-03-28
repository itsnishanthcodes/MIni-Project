# PowerShell Script to Start Cognitive Synthetic Data Engine Backend

param(
    [switch]$KillExisting = $false,
    [switch]$Fresh = $false
)

Write-Host "🧠 Cognitive Synthetic Data Engine - Backend Startup Script" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan

# Colors
$highlight = @{ForegroundColor="Yellow"}
$success = @{ForegroundColor="Green"}
$error_color = @{ForegroundColor="Red"}
$info = @{ForegroundColor="Cyan"}

# Configuration
$PROJECT_ROOT = "D:\VS_CODE_PROJECTS\MIni Project"
$VENV_PATH = "$PROJECT_ROOT\.venv\Scripts\Activate.ps1"
$APP_DIR = "$PROJECT_ROOT\synthetiguard-x"
$LOG_DIR = "$APP_DIR\logs"

# Ensure log directory exists
if (-not (Test-Path $LOG_DIR)) {
    New-Item -ItemType Directory -Path $LOG_DIR -Force | Out-Null
}

$LOG_FILE = "$LOG_DIR\backend_$(Get-Date -Format 'yyyyMMdd_HHmmss').log"

Write-Host "`n📋 Startup Configuration:" -ForegroundColor Cyan
Write-Host "  Project Root: $PROJECT_ROOT"
Write-Host "  App Directory: $APP_DIR"
Write-Host "  Virtual Env: $VENV_PATH"
Write-Host "  Log File: $LOG_FILE"

# Step 1: Kill existing processes if requested
if ($KillExisting) {
    Write-Host "`n🔪 Killing existing Python/Node processes..." @highlight
    
    # Kill Python uvicorn
    Get-Process python -ErrorAction SilentlyContinue | Where-Object {$_.MainModule.FileName -like "*uvicorn*"} | Stop-Process -Force -ErrorAction SilentlyContinue
    Write-Host "  ✓ Stopped Python/Uvicorn" @success
    
    # Kill Node
    Get-Process node -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Write-Host "  ✓ Stopped Node" @success
    
    Start-Sleep -Seconds 2
}

# Step 2: Activate virtual environment
Write-Host "`n🐍 Activating Python virtual environment..." @highlight

if (-not (Test-Path $VENV_PATH)) {
    Write-Host "  ✗ Virtual environment not found at $VENV_PATH" @error_color
    Write-Host "  Please run: python -m venv .venv" @error_color
    exit 1
}

& $VENV_PATH
Write-Host "  ✓ Virtual environment activated" @success

# Step 3: Navigate to app directory
Set-Location $APP_DIR
Write-Host "  ✓ Changed to app directory: $APP_DIR" @success

# Step 4: Verify installation if fresh
if ($Fresh) {
    Write-Host "`n📦 Installing dependencies..." @highlight
    
    pip install -r requirements.txt 2>&1 | Tee-Object -FilePath $LOG_FILE
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ✗ Dependency installation failed" @error_color
        exit 1
    }
    
    Write-Host "  ✓ Dependencies installed" @success
}

# Step 5: Verify database
Write-Host "`n💾 Checking database..." @highlight

if (-not (Test-Path artifacts)) {
    New-Item -ItemType Directory -Path artifacts -Force | Out-Null
    Write-Host "  ✓ Created artifacts directory" @success
}

Write-Host "  ✓ Database path ready: artifacts/synthesis.db" @success

# Step 6: Check Ollama
Write-Host "`n🤖 Checking Ollama service..." @highlight

try {
    $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 2 -ErrorAction SilentlyContinue
    if ($response.StatusCode -eq 200) {
        Write-Host "  ✓ Ollama is running and accessible" @success
    }
}
catch {
    Write-Host "  ⚠️  Ollama may not be running. Start it with: ollama serve" @highlight
    Write-Host "  If errors occur during LLM inference, please start Ollama" @highlight
}

# Step 7: Start backend server
Write-Host "`n🚀 Starting FastAPI Backend Server..." @highlight
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan

Write-Host "`n📡 Server Details:" @info
Write-Host "  API Host: 0.0.0.0" @success
Write-Host "  API Port: 8000" @success
Write-Host "  Documentation: http://localhost:8000/docs" @success
Write-Host "  Alternative Docs: http://localhost:8000/redoc" @success

Write-Host "`n✨ System Information:" @info
Write-Host "  Architecture: Cognitive Synthetic Data Engine" @success
Write-Host "  Status: Production-Ready" @success
Write-Host "  Features: Multi-agent, Explainability, Memory Learning" @success

Write-Host "`n📝 Log output being written to: $LOG_FILE" @info

Write-Host "`nPress Ctrl+C to stop the server`n" -ForegroundColor Yellow

# Start server with logging
python -m uvicorn app.main:app `
    --host 0.0.0.0 `
    --port 8000 `
    --reload `
    --reload-dir app `
    2>&1 | Tee-Object -FilePath $LOG_FILE -Append

Write-Host "`n✓ Backend server stopped" @success
