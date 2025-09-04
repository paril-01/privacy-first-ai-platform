Write-Host "🚀 Setting up GitHub Repository for Privacy-First AI Platform" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green

# Check if we're in the right directory
if (-not (Test-Path "README.md")) {
    Write-Host "❌ Error: Please run this script from the privacy-platform directory" -ForegroundColor Red
    exit 1
}

Write-Host "📝 Please create a GitHub repository first:" -ForegroundColor Yellow
Write-Host "   1. Go to https://github.com/new" -ForegroundColor White
Write-Host "   2. Repository name: privacy-first-ai-platform" -ForegroundColor White
Write-Host "   3. Description: 🔒 Privacy-First AI Platform - Secure, Private, Intelligent" -ForegroundColor White
Write-Host "   4. Make it Public" -ForegroundColor White
Write-Host "   5. Don't initialize with README" -ForegroundColor White
Write-Host ""

$GITHUB_USERNAME = Read-Host "Enter your GitHub username"
$REPO_NAME = Read-Host "Enter your repository name (default: privacy-first-ai-platform)"
if ([string]::IsNullOrEmpty($REPO_NAME)) {
    $REPO_NAME = "privacy-first-ai-platform"
}

Write-Host ""
Write-Host "🔗 Adding GitHub remote..." -ForegroundColor Blue
git remote add origin "https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"

Write-Host "📤 Pushing to GitHub..." -ForegroundColor Blue
git branch -M main
git push -u origin main

Write-Host ""
Write-Host "✅ Successfully pushed to GitHub!" -ForegroundColor Green
Write-Host "🌐 Repository URL: https://github.com/$GITHUB_USERNAME/$REPO_NAME" -ForegroundColor Cyan
Write-Host ""
Write-Host "🚀 Next step: Deploy to Railway" -ForegroundColor Yellow
Write-Host "   Run: .\setup_railway.ps1" -ForegroundColor White