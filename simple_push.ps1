Write-Host "GitHub Push Script for Privacy-First AI Platform" -ForegroundColor Green

$GITHUB_USERNAME = Read-Host "Enter your GitHub username"

if ([string]::IsNullOrEmpty($GITHUB_USERNAME)) {
    Write-Host "Error: GitHub username is required" -ForegroundColor Red
    exit 1
}

Write-Host "Adding GitHub remote..." -ForegroundColor Blue
git remote add origin "https://github.com/$GITHUB_USERNAME/privacy-first-ai-platform.git"

Write-Host "Pushing to GitHub..." -ForegroundColor Blue
git branch -M main
git push -u origin main

Write-Host "Done! Check your repository at:" -ForegroundColor Green
Write-Host "https://github.com/$GITHUB_USERNAME/privacy-first-ai-platform" -ForegroundColor Cyan