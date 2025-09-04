Write-Host "🚂 Deploying Privacy-First AI Platform to Railway" -ForegroundColor Green
Write-Host "===================================================" -ForegroundColor Green

# Check if Railway CLI is installed
$railwayInstalled = Get-Command railway -ErrorAction SilentlyContinue
if (-not $railwayInstalled) {
    Write-Host "📦 Installing Railway CLI..." -ForegroundColor Yellow
    npm install -g @railway/cli
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Failed to install Railway CLI. Please install Node.js first." -ForegroundColor Red
        Write-Host "Download from: https://nodejs.org/" -ForegroundColor Cyan
        exit 1
    }
}

Write-Host "🔐 Logging into Railway..." -ForegroundColor Blue
railway login

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to login to Railway" -ForegroundColor Red
    exit 1
}

Write-Host "🆕 Creating new Railway project..." -ForegroundColor Blue
railway init

Write-Host "🚀 Deploying to Railway..." -ForegroundColor Blue
railway up

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "🎉 DEPLOYMENT SUCCESSFUL!" -ForegroundColor Green
    Write-Host ""
    Write-Host "📋 IMPORTANT: Set Environment Variables" -ForegroundColor Yellow
    Write-Host "Go to your Railway dashboard and add these variables:" -ForegroundColor White
    Write-Host ""
    Write-Host "SECRET_KEY=your-super-secret-key-here-make-it-long-and-random-32-chars" -ForegroundColor Cyan
    Write-Host "ENCRYPTION_KEY=another-secret-key-for-encryption-also-32-chars-long" -ForegroundColor Cyan
    Write-Host "DEBUG=false" -ForegroundColor Cyan
    Write-Host "LOG_LEVEL=INFO" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "🔑 Generate secure keys with Python:" -ForegroundColor Yellow
    Write-Host "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(32))" -ForegroundColor White
    Write-Host ""
    Write-Host "🌐 Your app will be available at:" -ForegroundColor Green
    Write-Host "https://your-app-name.railway.app" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "🔍 Test these endpoints:" -ForegroundColor Yellow
    Write-Host "   - Health: /api/v1/health" -ForegroundColor White
    Write-Host "   - API Docs: /docs" -ForegroundColor White
    Write-Host "   - Web UI: /" -ForegroundColor White
} else {
    Write-Host ""
    Write-Host "❌ Deployment failed" -ForegroundColor Red
    Write-Host "Check Railway dashboard for logs and errors" -ForegroundColor Yellow
}