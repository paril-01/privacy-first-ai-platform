Write-Host "🚀 Pushing Privacy-First AI Platform to GitHub" -ForegroundColor Green
Write-Host "=================================================" -ForegroundColor Green

# Get GitHub username
$GITHUB_USERNAME = Read-Host "Enter your GitHub username"

# Validate input
if ([string]::IsNullOrEmpty($GITHUB_USERNAME)) {
    Write-Host "❌ Error: GitHub username is required" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "🔗 Adding GitHub remote..." -ForegroundColor Blue
try {
    git remote add origin "https://github.com/$GITHUB_USERNAME/privacy-first-ai-platform.git"
    Write-Host "✅ Remote added successfully" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Remote might already exist, continuing..." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "📤 Pushing to GitHub..." -ForegroundColor Blue
git branch -M main
git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "🎉 SUCCESS! Code pushed to GitHub!" -ForegroundColor Green
    Write-Host "🌐 Repository URL: https://github.com/$GITHUB_USERNAME/privacy-first-ai-platform" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "📊 Repository Stats:" -ForegroundColor Yellow
    Write-Host "   - Files: 80+ files committed" -ForegroundColor White
    Write-Host "   - Backend: Complete FastAPI application" -ForegroundColor White
    Write-Host "   - Frontend: Interactive web interface" -ForegroundColor White
    Write-Host "   - Mobile: Flutter app foundation" -ForegroundColor White
    Write-Host "   - Deployment: Railway ready" -ForegroundColor White
    Write-Host ""
    Write-Host "🚀 Next Step: Deploy to Railway!" -ForegroundColor Green
    Write-Host "   1. Go to https://railway.app" -ForegroundColor White
    Write-Host "   2. Login with GitHub" -ForegroundColor White
    Write-Host "   3. New Project -> Deploy from GitHub repo" -ForegroundColor White
    Write-Host "   4. Select: privacy-first-ai-platform" -ForegroundColor White
    Write-Host "   5. Set environment variables" -ForegroundColor White
    Write-Host ""
    Write-Host "📖 See DEPLOYMENT_GUIDE.md for detailed instructions" -ForegroundColor Cyan
} else {
    Write-Host ""
    Write-Host "❌ Error pushing to GitHub" -ForegroundColor Red
    Write-Host "Please check:" -ForegroundColor Yellow
    Write-Host "   1. Repository exists on GitHub" -ForegroundColor White
    Write-Host "   2. You have push permissions" -ForegroundColor White
    Write-Host "   3. GitHub username is correct" -ForegroundColor White
}