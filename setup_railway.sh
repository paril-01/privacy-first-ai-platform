#!/bin/bash

echo "🚂 Setting up Railway Deployment"
echo "================================"

# Check if Railway CLI is installed
if ! command -v railway &> /dev/null; then
    echo "📦 Installing Railway CLI..."
    npm install -g @railway/cli
fi

echo "🔐 Logging into Railway..."
railway login

echo "🆕 Creating new Railway project..."
railway init

echo "⚙️  Setting up environment variables..."
echo "Please set these environment variables in Railway dashboard:"
echo ""
echo "SECRET_KEY=your-super-secret-key-here-make-it-long-and-random-32-chars"
echo "ENCRYPTION_KEY=another-secret-key-for-encryption-also-32-chars-long"
echo "DEBUG=false"
echo "LOG_LEVEL=INFO"
echo ""

read -p "Press Enter after setting environment variables in Railway dashboard..."

echo "🚀 Deploying to Railway..."
railway up

echo ""
echo "✅ Deployment initiated!"
echo "🌐 Check your Railway dashboard for deployment status"
echo "📊 Your app will be available at: https://your-app-name.railway.app"
echo ""
echo "🔍 Test endpoints:"
echo "   - Health: https://your-app-name.railway.app/api/v1/health"
echo "   - API Docs: https://your-app-name.railway.app/api/v1/docs"
echo "   - Web UI: https://your-app-name.railway.app"