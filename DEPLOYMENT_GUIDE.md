# 🚀 Privacy-First AI Platform - Deployment Guide

This guide will help you deploy the complete Privacy-First AI Platform (frontend + backend) to Railway.

## 📋 Prerequisites

- GitHub account
- Railway account (sign up at https://railway.app)
- Node.js installed (for Railway CLI)

## 🎯 Quick Deployment (Recommended)

### Step 1: Create GitHub Repository

1. **Go to GitHub**: https://github.com/new
2. **Repository Settings**:
   - Name: `privacy-first-ai-platform`
   - Description: `🔒 Privacy-First AI Platform - Secure, Private, Intelligent`
   - Visibility: Public
   - **Don't** initialize with README, .gitignore, or license

3. **Run the setup script**:
   ```powershell
   # Windows PowerShell
   .\setup_github.ps1
   ```
   
   Or manually:
   ```bash
   # Replace YOUR_USERNAME with your GitHub username
   git remote add origin https://github.com/YOUR_USERNAME/privacy-first-ai-platform.git
   git branch -M main
   git push -u origin main
   ```

### Step 2: Deploy to Railway

#### Option A: Web Dashboard (Easiest)

1. **Go to Railway**: https://railway.app
2. **Sign in** with your GitHub account
3. **Create New Project** → **Deploy from GitHub repo**
4. **Select** your `privacy-first-ai-platform` repository
5. **Railway will automatically**:
   - Detect the Dockerfile
   - Build and deploy your app
   - Provide a public URL

#### Option B: Railway CLI

```powershell
# Windows PowerShell
.\setup_railway.ps1
```

Or manually:
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway up
```

### Step 3: Configure Environment Variables

In your Railway dashboard, add these environment variables:

```env
SECRET_KEY=your-super-secret-key-here-make-it-long-and-random-32-chars
ENCRYPTION_KEY=another-secret-key-for-encryption-also-32-chars-long
DEBUG=false
LOG_LEVEL=INFO
```

**Important**: Generate secure random keys:
```python
import secrets
print("SECRET_KEY=" + secrets.token_urlsafe(32))
print("ENCRYPTION_KEY=" + secrets.token_urlsafe(32))
```

## 🌐 Access Your Deployed Platform

After deployment, you'll get a Railway URL like: `https://your-app-name.railway.app`

### Available Endpoints:

- **🏠 Web Interface**: `https://your-app-name.railway.app`
- **📚 API Documentation**: `https://your-app-name.railway.app/api/v1/docs`
- **❤️ Health Check**: `https://your-app-name.railway.app/api/v1/health`
- **📊 Status**: `https://your-app-name.railway.app/api/v1/status`

## 🧪 Testing Your Deployment

### 1. Health Check
```bash
curl https://your-app-name.railway.app/api/v1/health
```

### 2. Web Interface
Open `https://your-app-name.railway.app` in your browser and test:
- User registration/login
- API endpoints
- Privacy features

### 3. API Documentation
Visit `https://your-app-name.railway.app/api/v1/docs` for interactive API testing.

## 🔧 Advanced Configuration

### Custom Domain

1. In Railway dashboard → Settings → Domains
2. Add your custom domain
3. Update DNS records as instructed

### Database Configuration

For production, add a PostgreSQL database:

1. Railway dashboard → Add Service → PostgreSQL
2. Copy the DATABASE_URL
3. Add to environment variables

### Environment Variables Reference

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `SECRET_KEY` | JWT signing key | - | ✅ |
| `ENCRYPTION_KEY` | Data encryption key | - | ✅ |
| `DATABASE_URL` | Database connection | SQLite | ❌ |
| `DEBUG` | Debug mode | false | ❌ |
| `LOG_LEVEL` | Logging level | INFO | ❌ |
| `ALLOWED_ORIGINS` | CORS origins | Auto-detected | ❌ |

## 🐛 Troubleshooting

### Build Failures

1. **Check logs** in Railway dashboard
2. **Verify** all files are committed to GitHub
3. **Ensure** Dockerfile is in root directory

### Runtime Errors

1. **Check environment variables** are set correctly
2. **View application logs** in Railway dashboard
3. **Test health endpoint**: `/api/v1/health`

### CORS Issues

The app automatically allows Railway domains. For custom domains:
```env
ALLOWED_ORIGINS=https://yourdomain.com,https://your-app.railway.app
```

## 📊 Monitoring

### Built-in Monitoring

- **Health Check**: `/api/v1/health`
- **Status**: `/api/v1/status`
- **Logs**: Railway dashboard → Logs tab

### Custom Monitoring

Add monitoring services:
```env
# Example: Sentry for error tracking
SENTRY_DSN=your-sentry-dsn
```

## 🔄 Updates and Redeployment

### Automatic Deployment

Railway automatically redeploys when you push to GitHub:

```bash
# Make changes
git add .
git commit -m "Update feature"
git push origin main
# Railway automatically redeploys
```

### Manual Deployment

```bash
railway up
```

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Railway Cloud                            │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐    ┌─────────────────┐                │
│  │   Frontend      │    │   Backend API   │                │
│  │   (Static)      │    │   (FastAPI)     │                │
│  │   - HTML/CSS/JS │    │   - REST API    │                │
│  │   - Web UI      │    │   - Auth        │                │
│  └─────────────────┘    │   - Privacy     │                │
│           │              │   - AI/ML       │                │
│           └──────────────┤   - Database    │                │
│                          └─────────────────┘                │
├─────────────────────────────────────────────────────────────┤
│                    External Services                        │
│  ┌─────────────────┐    ┌─────────────────┐                │
│  │   PostgreSQL    │    │   Redis Cache   │                │
│  │   (Optional)    │    │   (Optional)    │                │
│  └─────────────────┘    └─────────────────┘                │
└─────────────────────────────────────────────────────────────┘
```

## 🎉 Success!

Your Privacy-First AI Platform is now deployed and ready to use!

### Next Steps:

1. **🧪 Test all features** using the web interface
2. **📱 Deploy mobile app** (Flutter) to app stores
3. **🔒 Set up production database** for better performance
4. **📊 Configure monitoring** and alerts
5. **🌐 Add custom domain** for branding

### Support:

- **📖 Documentation**: Check the README.md
- **🐛 Issues**: Create GitHub issues
- **💬 Community**: Join our Discord (if available)

---

**🔒 Privacy-First AI Platform - Deployed and Ready!** 🚀