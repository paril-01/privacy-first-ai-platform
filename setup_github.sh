#!/bin/bash

echo "🚀 Setting up GitHub Repository for Privacy-First AI Platform"
echo "============================================================"

# Check if we're in the right directory
if [ ! -f "README.md" ]; then
    echo "❌ Error: Please run this script from the privacy-platform directory"
    exit 1
fi

echo "📝 Please create a GitHub repository first:"
echo "   1. Go to https://github.com/new"
echo "   2. Repository name: privacy-first-ai-platform"
echo "   3. Description: 🔒 Privacy-First AI Platform - Secure, Private, Intelligent"
echo "   4. Make it Public"
echo "   5. Don't initialize with README"
echo ""

read -p "Enter your GitHub username: " GITHUB_USERNAME
read -p "Enter your repository name (default: privacy-first-ai-platform): " REPO_NAME
REPO_NAME=${REPO_NAME:-privacy-first-ai-platform}

echo ""
echo "🔗 Adding GitHub remote..."
git remote add origin https://github.com/$GITHUB_USERNAME/$REPO_NAME.git

echo "📤 Pushing to GitHub..."
git branch -M main
git push -u origin main

echo ""
echo "✅ Successfully pushed to GitHub!"
echo "🌐 Repository URL: https://github.com/$GITHUB_USERNAME/$REPO_NAME"
echo ""
echo "🚀 Next step: Deploy to Railway"
echo "   Run: ./setup_railway.sh"