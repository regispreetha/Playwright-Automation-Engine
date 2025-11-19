# Social Media Automation System

A comprehensive, production-ready Playwright automation system for social media posting workflows with n8n integration. Supports LinkedIn, Twitter/X, Instagram, Facebook, YouTube, and TikTok.

## Features

### Multi-Platform Support
- **LinkedIn**: Personal posts, company pages, articles, stories, connection automation
- **Twitter/X**: Tweets, threads, images, polls, retweets
- **Instagram**: Feed posts, stories, reels, carousels
- **Facebook**: Personal posts, page posts, group posts
- **YouTube**: Video uploads, shorts, playlist management
- **TikTok**: Video posts with custom settings

### Content Management
- Multi-format support: text, images, videos, carousels
- Automatic image resizing and optimization
- Video format conversion and compression
- Hashtag optimization and suggestion engine
- Content scheduling and queue management

### Advanced Features
- Cross-platform simultaneous posting
- Platform-specific content optimization
- A/B testing for post variations
- Automatic retry logic for failed posts
- Post performance tracking and analytics
- Anti-detection measures for browser automation

### n8n Integration
- REST API endpoints for triggering posts
- Webhook callbacks for post status updates
- JSON payload processing from n8n workflows
- Batch posting capabilities
- Error reporting back to n8n

## Quick Start

### Prerequisites
- Python 3.11+
- Docker and Docker Compose (optional)
- ffmpeg (for video processing)
- Social media account credentials

### Installation

1. **Clone the repository**
```bash
cd social_media_automation
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
playwright install chromium firefox webkit
```

4. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your credentials and settings
```

5. **Run the application**
```bash
python main.py
```

The API will be available at `http://localhost:8000`

### Docker Deployment

1. **Build and run with Docker Compose**
```bash
docker-compose up -d
```

2. **View logs**
```bash
docker-compose logs -f api
```

3. **Stop services**
```bash
docker-compose down
```

## API Documentation

Once the application is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

#### Single Platform Post
```bash
POST /api/v1/post/single
```

**Request Body:**
```json
{
  "platform": "linkedin",
  "text": "Your post content here #hashtag",
  "media": ["/path/to/image.jpg"],
  "account_id": "default",
  "post_type": "feed",
  "credentials": {
    "email": "your-email@example.com",
    "password": "your-password"
  },
  "metadata": {},
  "callback_url": "https://your-n8n-instance/webhook/callback"
}
```

**Response:**
```json
{
  "success": true,
  "job_id": "job_abc123",
  "platform": "linkedin",
  "status": "queued",
  "message": "Post queued for linkedin"
}
```

#### Multi-Platform Post
```bash
POST /api/v1/post/multi
```

**Request Body:**
```json
{
  "platforms": ["linkedin", "twitter", "instagram"],
  "text": "Multi-platform post content",
  "media": ["/path/to/image.jpg"],
  "optimize_per_platform": true,
  "callback_url": "https://your-n8n-instance/webhook/callback"
}
```

#### Content Optimization
```bash
POST /api/v1/content/optimize
```

**Request Body:**
```json
{
  "platform": "instagram",
  "text": "Original post text",
  "media": ["/path/to/image.jpg"],
  "optimize_hashtags": true,
  "optimize_text": true,
  "optimize_media": true,
  "generate_suggestions": true
}
```

#### Schedule Post
```bash
POST /api/v1/schedule
```

**Request Body:**
```json
{
  "platform": "linkedin",
  "text": "Scheduled post content",
  "scheduled_time": "2025-12-01T15:00:00",
  "timezone": "America/New_York"
}
```

#### Get Analytics
```bash
GET /api/v1/analytics/{post_id}
```

**Response:**
```json
{
  "success": true,
  "post_id": "post_123",
  "analytics": {
    "platform": "linkedin",
    "impressions": 1500,
    "engagements": 75,
    "likes": 50,
    "comments": 15,
    "shares": 10,
    "engagement_rate": 5.0
  }
}
```

## n8n Integration

### Setup n8n Workflow

1. **Create HTTP Request Node**
   - Method: POST
   - URL: `http://your-api:8000/api/v1/post/single`
   - Body Content Type: JSON
   - Add your post data in JSON format

2. **Add Webhook Node** (for callbacks)
   - Webhook Path: `/webhook/social-media-callback`
   - HTTP Method: POST
   - Response Mode: Immediately

3. **Example Workflow**

```json
{
  "nodes": [
    {
      "name": "Schedule Trigger",
      "type": "n8n-nodes-base.scheduleTrigger",
      "position": [250, 300]
    },
    {
      "name": "Post to LinkedIn",
      "type": "n8n-nodes-base.httpRequest",
      "parameters": {
        "url": "http://social-media-automation:8000/api/v1/post/single",
        "method": "POST",
        "bodyParameters": {
          "platform": "linkedin",
          "text": "Automated post from n8n",
          "account_id": "default"
        }
      },
      "position": [450, 300]
    }
  ]
}
```

## Configuration

### Browser Settings
```python
BROWSER_TYPE=chromium  # chromium, firefox, webkit
HEADLESS=true
STEALTH_MODE=true
RANDOM_USER_AGENT=true
```

### Platform Settings
Each platform can be enabled/disabled:
```python
ENABLE_LINKEDIN=true
ENABLE_TWITTER=true
ENABLE_INSTAGRAM=true
ENABLE_FACEBOOK=true
ENABLE_YOUTUBE=true
ENABLE_TIKTOK=true
```

### Content Processing
```python
MAX_IMAGE_SIZE=10485760  # 10MB
MAX_VIDEO_SIZE=524288000  # 500MB
IMAGE_QUALITY=85
VIDEO_CODEC=libx264
VIDEO_BITRATE=2M
```

## Platform-Specific Features

### LinkedIn
- **Personal Posts**: Standard feed posts with text and media
- **Company Pages**: Post to company pages you manage
- **Articles**: Long-form article publishing
- **Stories**: 24-hour ephemeral content
- **Connection Automation**: Send connection requests

### Twitter/X
- **Tweets**: Standard 280-character tweets
- **Threads**: Multi-tweet threads with auto-numbering
- **Media**: Up to 4 images or 1 video per tweet
- **Polls**: Create polls with multiple options
- **Retweets**: Retweet or quote tweet

### Instagram
- **Feed Posts**: Standard posts with up to 10 images
- **Stories**: 24-hour stories with interactive elements
- **Reels**: Short-form vertical videos
- **Carousel**: Multiple images in a single post

### Facebook
- **Personal Posts**: Post to your timeline
- **Page Posts**: Post to pages you manage
- **Group Posts**: Post to groups (with permissions)
- **Events**: Create and promote events

### YouTube
- **Video Uploads**: Full-length video uploads with metadata
- **Shorts**: Vertical short-form videos (<60s)
- **Thumbnails**: Custom thumbnail selection
- **Playlists**: Playlist management

### TikTok
- **Video Posts**: Upload videos with captions
- **Privacy Settings**: Public, friends, private
- **Duet/Stitch**: Enable or disable duet and stitch features

## Security & Anti-Detection

### Stealth Features
- Human-like mouse movements and typing
- Random delays between actions
- Realistic scrolling patterns
- User-agent and viewport rotation
- Canvas fingerprint randomization
- WebGL fingerprint protection

### Session Management
- Cookie persistence across runs
- Session validation before posting
- Automatic re-authentication
- Multi-account rotation
- Rate limiting compliance

## Analytics & Reporting

### Performance Tracking
- Post reach and engagement metrics
- Click-through rates for links
- Hashtag performance analysis
- Best posting time recommendations
- A/B test result analysis

### Available Metrics
- Impressions
- Engagements (likes, comments, shares)
- Click-through rate
- Engagement rate
- Platform-specific metrics

## Error Handling

### Automatic Retry
- Configurable retry attempts
- Exponential backoff
- Error classification
- Screenshot capture on failures

### Logging
- Comprehensive logging system
- Log rotation and retention
- Different log levels (DEBUG, INFO, WARNING, ERROR)
- Structured log format

## Development

### Running Tests
```bash
pytest tests/ -v
```

### Code Formatting
```bash
black .
flake8 .
mypy .
```

### Adding a New Platform

1. Create platform file in `platforms/`
2. Inherit from `BasePlatform`
3. Implement `create_post()` method
4. Add platform configuration in `config/platform_configs.py`
5. Add credentials to `.env`

## Troubleshooting

### Common Issues

1. **Login Failures**
   - Verify credentials in `.env`
   - Check for 2FA requirements
   - Ensure session files have proper permissions

2. **Media Upload Failures**
   - Check file size limits
   - Verify file format compatibility
   - Ensure ffmpeg is installed for video processing

3. **Browser Automation Issues**
   - Update Playwright browsers: `playwright install`
   - Try headful mode: `HEADLESS=false`
   - Check browser compatibility

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- GitHub Issues: [Create an issue]
- Documentation: See `/docs` folder
- Examples: See `/examples` folder

## Acknowledgments

Built with:
- [Playwright](https://playwright.dev/) - Browser automation
- [FastAPI](https://fastapi.tiangolo.com/) - Web framework
- [n8n](https://n8n.io/) - Workflow automation
- [Pillow](https://python-pillow.org/) - Image processing
- [FFmpeg](https://ffmpeg.org/) - Video processing
