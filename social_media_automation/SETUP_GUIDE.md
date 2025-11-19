# Setup Guide - Social Media Automation System

This guide will walk you through setting up the Social Media Automation System from scratch.

## Table of Contents
1. [System Requirements](#system-requirements)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Platform Setup](#platform-setup)
5. [n8n Integration](#n8n-integration)
6. [Testing](#testing)
7. [Production Deployment](#production-deployment)
8. [Troubleshooting](#troubleshooting)

## System Requirements

### Hardware
- **CPU**: 2+ cores recommended
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 10GB free space (more for media storage)

### Software
- **Python**: 3.11 or higher
- **Docker**: 20.10+ (optional, for containerized deployment)
- **Docker Compose**: 2.0+ (optional)
- **ffmpeg**: Latest version (for video processing)
- **Git**: For cloning the repository

### Operating Systems
- Linux (Ubuntu 20.04+, Debian 11+, CentOS 8+)
- macOS 11+
- Windows 10/11 with WSL2

## Installation

### Option 1: Local Installation

#### Step 1: Clone Repository
```bash
git clone https://github.com/yourusername/social-media-automation.git
cd social-media-automation
```

#### Step 2: Create Virtual Environment
```bash
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

#### Step 3: Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install -y ffmpeg libmagic1 python3-dev
```

**macOS:**
```bash
brew install ffmpeg libmagic
```

**Windows:**
- Download ffmpeg from https://ffmpeg.org/download.html
- Add ffmpeg to PATH

#### Step 4: Install Python Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

#### Step 5: Install Playwright Browsers
```bash
playwright install chromium firefox webkit
playwright install-deps
```

### Option 2: Docker Installation

#### Step 1: Install Docker
Follow instructions at https://docs.docker.com/get-docker/

#### Step 2: Clone Repository
```bash
git clone https://github.com/yourusername/social-media-automation.git
cd social-media-automation
```

#### Step 3: Build and Run
```bash
docker-compose up -d
```

## Configuration

### Step 1: Create Environment File
```bash
cp .env.example .env
```

### Step 2: Edit Configuration

Open `.env` in your preferred editor and configure:

#### Basic Settings
```bash
APP_NAME=Social Media Automation System
ENVIRONMENT=production  # or development
DEBUG=false
API_HOST=0.0.0.0
API_PORT=8000
```

#### Browser Settings
```bash
BROWSER_TYPE=chromium
HEADLESS=true
STEALTH_MODE=true
RANDOM_USER_AGENT=true
```

#### Security Settings
```bash
API_KEY=your-random-api-key-here
SECRET_KEY=your-super-secret-key-change-in-production-32chars
ENCRYPTION_KEY=another-32-character-encryption-key-here
```

Generate secure keys:
```bash
# Generate random keys
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Platform Setup

### LinkedIn

1. **Get Credentials**
   - Email and password for your LinkedIn account
   - Ensure you have access to any company pages you want to post to

2. **Configure**
```bash
LINKEDIN_EMAIL=your-email@example.com
LINKEDIN_PASSWORD=your-password
```

3. **First Login**
   - Run in headed mode first: `HEADLESS=false python main.py`
   - Complete any 2FA prompts manually
   - Session will be saved for future use

### Twitter/X

1. **Get Credentials**
   - Email/username and password
   - Phone number may be required for verification

2. **Configure**
```bash
TWITTER_EMAIL=your-email@example.com
TWITTER_PASSWORD=your-password
```

3. **Important Notes**
   - Twitter may require phone verification
   - Save session after first successful login

### Instagram

1. **Get Credentials**
   - Username and password
   - Avoid using main account; create a dedicated automation account

2. **Configure**
```bash
INSTAGRAM_USERNAME=your-username
INSTAGRAM_PASSWORD=your-password
```

3. **Best Practices**
   - Use a phone number for verification
   - Complete profile (bio, profile picture)
   - Post manually a few times before automation

### Facebook

1. **Get Credentials**
   - Email and password
   - Access to pages/groups you want to post to

2. **Configure**
```bash
FACEBOOK_EMAIL=your-email@example.com
FACEBOOK_PASSWORD=your-password
```

3. **Setup**
   - Ensure 2FA is configured
   - First login may require verification

### YouTube

1. **Get Credentials**
   - Google account email and password
   - YouTube channel must be created

2. **Configure**
```bash
YOUTUBE_EMAIL=your-gmail@gmail.com
YOUTUBE_PASSWORD=your-password
```

3. **Requirements**
   - Channel must be verified for uploads >15 minutes
   - Complete YouTube Studio setup

### TikTok

1. **Get Credentials**
   - Email/phone and password
   - Creator account recommended

2. **Configure**
```bash
TIKTOK_EMAIL=your-email@example.com
TIKTOK_PASSWORD=your-password
```

## n8n Integration

### Step 1: Install n8n

**Using Docker Compose** (recommended):
Already included in docker-compose.yml

**Standalone Installation**:
```bash
npm install -g n8n
n8n start
```

### Step 2: Configure Webhook URL
```bash
N8N_WEBHOOK_URL=http://localhost:5678/webhook/social-media
N8N_API_KEY=your-n8n-api-key
```

### Step 3: Import Example Workflows

1. Open n8n at http://localhost:5678
2. Go to Workflows → Import
3. Select workflow files from `examples/n8n_workflows/`
4. Configure credentials and test

### Step 4: Test Integration

**Create Test Workflow:**
1. Add HTTP Request node
2. URL: `http://localhost:8000/api/v1/post/single`
3. Method: POST
4. Body:
```json
{
  "platform": "linkedin",
  "text": "Test post from n8n!",
  "account_id": "default"
}
```
5. Execute workflow

## Testing

### Run Health Check
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2025-01-01T12:00:00"
}
```

### Test Single Post
```bash
curl -X POST http://localhost:8000/api/v1/post/single \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "linkedin",
    "text": "Test post",
    "account_id": "default"
  }'
```

### Run Test Suite
```bash
pytest tests/ -v
```

## Production Deployment

### Using Docker Compose

1. **Update Environment**
```bash
ENVIRONMENT=production
DEBUG=false
HEADLESS=true
```

2. **Build Production Image**
```bash
docker-compose build
```

3. **Start Services**
```bash
docker-compose up -d
```

4. **Monitor Logs**
```bash
docker-compose logs -f api
```

### Using Systemd (Linux)

1. **Create Service File**
```bash
sudo nano /etc/systemd/system/social-media-automation.service
```

2. **Add Configuration**
```ini
[Unit]
Description=Social Media Automation System
After=network.target

[Service]
Type=simple
User=youruser
WorkingDirectory=/path/to/social-media-automation
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

3. **Enable and Start**
```bash
sudo systemctl enable social-media-automation
sudo systemctl start social-media-automation
sudo systemctl status social-media-automation
```

### Reverse Proxy (nginx)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

## Troubleshooting

### Issue: Login Failures

**Solution:**
1. Verify credentials in `.env`
2. Run in headed mode to see issues:
   ```bash
   HEADLESS=false python main.py
   ```
3. Complete any verification steps manually
4. Check for platform blocks/restrictions

### Issue: Media Upload Failures

**Solution:**
1. Check file sizes against platform limits
2. Verify ffmpeg installation:
   ```bash
   ffmpeg -version
   ```
3. Test media optimization:
   ```bash
   python -c "from content_processor.image_optimizer import image_optimizer; print('Image optimizer OK')"
   ```

### Issue: Browser Not Found

**Solution:**
```bash
playwright install chromium
playwright install-deps
```

### Issue: Permission Denied

**Solution:**
```bash
chmod -R 755 storage/
chmod +x main.py
```

### Issue: Port Already in Use

**Solution:**
```bash
# Change port in .env
API_PORT=8001

# Or kill process on port 8000
lsof -ti:8000 | xargs kill -9
```

### Issue: Session Expired

**Solution:**
1. Delete session files:
   ```bash
   rm storage/sessions/*
   ```
2. Re-authenticate in headed mode
3. Save new session

## Security Best Practices

1. **Credentials**
   - Never commit `.env` to version control
   - Use environment-specific `.env` files
   - Rotate passwords regularly

2. **API Security**
   - Use strong API keys
   - Enable rate limiting
   - Use HTTPS in production

3. **Session Management**
   - Secure session storage
   - Regular session cleanup
   - Monitor for unusual activity

4. **Monitoring**
   - Enable logging
   - Set up alerts for failures
   - Review logs regularly

## Next Steps

1. Review API documentation at http://localhost:8000/docs
2. Import example n8n workflows
3. Set up monitoring and alerting
4. Configure backup for session data
5. Test all platforms before production use

## Support

- Documentation: `/docs`
- Examples: `/examples`
- Issues: GitHub Issues
- Community: Discord/Slack

## Updates

Check for updates regularly:
```bash
git pull origin main
pip install -r requirements.txt --upgrade
playwright install chromium
```

---

Happy Automating! 🚀
