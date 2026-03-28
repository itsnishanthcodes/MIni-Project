# PowerShell Script to Start Cognitive Synthetic Data Engine Frontend

param(
    [switch]$KillExisting = $false,
    [switch]$Fresh = $false
)

Write-Host "🧠 Cognitive Synthetic Data Engine - Frontend Startup Script" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan

# Colors
$highlight = @{ForegroundColor="Yellow"}
$success = @{ForegroundColor="Green"}
$error_color = @{ForegroundColor="Red"}
$info = @{ForegroundColor="Cyan"}

# Configuration
$PROJECT_ROOT = "D:\VS_CODE_PROJECTS\MIni Project"
$FRONTEND_DIR = "$PROJECT_ROOT\synthetiguard-x\frontend"

Write-Host "`n📋 Startup Configuration:" -ForegroundColor Cyan
Write-Host "  Project Root: $PROJECT_ROOT"
Write-Host "  Frontend Directory: $FRONTEND_DIR"

# Step 1: Kill existing Node process if requested
if ($KillExisting) {
    Write-Host "`n🔪 Killing existing Node processes..." @highlight
    
    Get-Process node -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Write-Host "  ✓ Stopped Node process" @success
    
    Start-Sleep -Seconds 2
}

# Step 2: Navigate to frontend directory
Write-Host "`n📂 Navigating to frontend directory..." @highlight

if (-not (Test-Path $FRONTEND_DIR)) {
    Write-Host "  ✗ Frontend directory not found at $FRONTEND_DIR" @error_color
    exit 1
}

Set-Location $FRONTEND_DIR
Write-Host "  ✓ Changed to directory: $FRONTEND_DIR" @success

# Step 3: Install dependencies if fresh
if ($Fresh -or -not (Test-Path "node_modules")) {
    Write-Host "`n📦 Installing Node dependencies..." @highlight
    
    npm install
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ✗ npm install failed" @error_color
        exit 1
    }
    
    Write-Host "  ✓ Dependencies installed" @success
}

# Step 4: Check backend connectivity
Write-Host "`n🔗 Checking backend connectivity..." @highlight

$maxRetries = 5
$retryCount = 0
$backendOnline = $false

while ($retryCount -lt $maxRetries -and -not $backendOnline) {
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/v1/health" -TimeoutSec 2 -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            $backendOnline = $true
            Write-Host "  ✓ Backend is online and responding" @success
        }
    }
    catch {
        $retryCount++
        if ($retryCount -lt $maxRetries) {
            Write-Host "  ⚠️  Backend not ready yet (attempt $retryCount/$maxRetries), retrying..." @highlight
            Start-Sleep -Seconds 2
        }
        else {
            Write-Host "  ⚠️  Backend not responding. Please ensure backend is running:" @highlight
            Write-Host "     PowerShell: & .\START_BACKEND.ps1" @highlight
        }
    }
}

# Step 5: Start frontend
Write-Host "`n🚀 Starting Next.js Frontend Server..." @highlight
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan

Write-Host "`n📡 Server Details:" @info
Write-Host "  Frontend URL: http://127.0.0.1:3000" @success
Write-Host "  Environment: development (with hot reload)" @success
Write-Host "  Backend API: http://127.0.0.1:8000" @success

Write-Host "`n✨ System Information:" @info
Write-Host "  Framework: Next.js 14.2.5" @success
Write-Host "  React Version: 18.3.1" @success
Write-Host "  Styling: Tailwind CSS" @success
Write-Host "  Charts: Recharts" @success

Write-Host "`n📝 Features Available:" @info
Write-Host "  ✓ Dataset Upload & Profiling" @success
Write-Host "  ✓ Synthetic Data Generation" @success
Write-Host "  ✓ DRS Score Visualization" @success
Write-Host "  ✓ Validation Metrics Dashboard" @success
Write-Host "  ✓ Explainability Engine" @success
Write-Host "  ✓ Memory-Based Recommendations" @success

Write-Host "`nPress Ctrl+C to stop the server`n" -ForegroundColor Yellow

# Start frontend
npm run dev

Write-Host "`n✓ Frontend server stopped" @success
