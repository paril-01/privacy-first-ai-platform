Write-Host "🚂 Setting up Railway Deployment" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Green

# Check if Railway CLI is installed
$railwayInstalled = Get-Command railway -ErrorAction SilentlyContinue
if (-not $railwayInstalled) {
    Write-Host "📦 Installing Railway CLI..." -ForegroundColor Yellow
    npm install -g @railway/cli
}

Write-Host "🔐 Logging into Railway..." -ForegroundColor Blue
railway login

Write-Host "🆕 Creating new Railway project..." -ForegroundColor Blue
railway init

Write-Host "⚙️  Setting up environment variables..." -ForegroundColor Yellow
Write-Host "Please set these environment variables in Railway dashboard:" -ForegroundColor White
Write-Host ""
Write-Host "SECRET_KEY=your-super-secret-key-here-make-it-long-and-random-32-chars" -ForegroundColor Cyan
Write-Host "ENCRYPTION_KEY=another-secret-key-for-encryption-also-32-chars-long" -ForegroundColor Cyan
Write-Host "DEBUG=false" -ForegroundColor Cyan
Write-Host "LOG_LEVEL=INFO" -ForegroundColor Cyan
Write-Host ""

Read-Host "Press Enter after setting environment variables in Railway dashboard"

Write-Host "🚀 Deploying to Railway..." -ForegroundColor Blue
railway up

Write-Host ""
Write-Host "✅ Deployment initiated!" -ForegroundColor Green
Write-Host "🌐 Check your Railway dashboard for deployment status" -ForegroundColor Cyan
Write-Host "📊 Your app will be available at: https://your-app-name.railway.app" -ForegroundColor Cyan
Write-Host ""
Write-Host "🔍 Test endpoints:" -ForegroundColor Yellow
Write-Host "   - Health: https://your-app-name.railway.app/api/v1/health" -ForegroundColor White
Write-Host "   - API Docs: https://your-app-name.railway.app/api/v1/docs" -ForegroundColor White
Write-Host "   - Web UI: https://your-app-name.railway.app" -ForegroundColor White