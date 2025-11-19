"""
Configuration settings for Social Media Automation System
"""
from pydantic_settings import BaseSettings
from typing import Optional, List
from pathlib import Path
import os


class Settings(BaseSettings):
    """Application settings and configuration"""

    # Application Settings
    APP_NAME: str = "Social Media Automation System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"  # development, staging, production

    # API Settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_PREFIX: str = "/api/v1"
    API_KEY: Optional[str] = None

    # CORS Settings
    CORS_ORIGINS: List[str] = ["*"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]

    # Database Settings
    DATABASE_URL: str = "sqlite+aiosqlite:///./storage/social_media_automation.db"
    DATABASE_ECHO: bool = False

    # Redis Settings
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None

    # Browser Settings
    BROWSER_TYPE: str = "chromium"  # chromium, firefox, webkit
    HEADLESS: bool = True
    SLOW_MO: int = 100  # Delay in ms between actions
    BROWSER_TIMEOUT: int = 60000  # 60 seconds

    # Anti-Detection Settings
    STEALTH_MODE: bool = True
    RANDOM_USER_AGENT: bool = True
    CANVAS_FINGERPRINT: bool = True
    WEBGL_FINGERPRINT: bool = True

    # Proxy Settings
    PROXY_ENABLED: bool = False
    PROXY_SERVER: Optional[str] = None
    PROXY_USERNAME: Optional[str] = None
    PROXY_PASSWORD: Optional[str] = None
    PROXY_ROTATION: bool = False

    # Storage Paths
    BASE_DIR: Path = Path(__file__).parent.parent
    STORAGE_DIR: Path = BASE_DIR / "storage"
    MEDIA_DIR: Path = STORAGE_DIR / "media"
    SESSION_DIR: Path = STORAGE_DIR / "sessions"
    LOG_DIR: Path = STORAGE_DIR / "logs"

    # Content Processing Settings
    MAX_IMAGE_SIZE: int = 10 * 1024 * 1024  # 10MB
    MAX_VIDEO_SIZE: int = 500 * 1024 * 1024  # 500MB
    IMAGE_QUALITY: int = 85  # JPEG quality
    VIDEO_CODEC: str = "libx264"
    VIDEO_BITRATE: str = "2M"

    # Platform Credentials
    LINKEDIN_EMAIL: Optional[str] = None
    LINKEDIN_PASSWORD: Optional[str] = None
    TWITTER_EMAIL: Optional[str] = None
    TWITTER_PASSWORD: Optional[str] = None
    INSTAGRAM_USERNAME: Optional[str] = None
    INSTAGRAM_PASSWORD: Optional[str] = None
    FACEBOOK_EMAIL: Optional[str] = None
    FACEBOOK_PASSWORD: Optional[str] = None
    YOUTUBE_EMAIL: Optional[str] = None
    YOUTUBE_PASSWORD: Optional[str] = None
    TIKTOK_EMAIL: Optional[str] = None
    TIKTOK_PASSWORD: Optional[str] = None

    # n8n Integration Settings
    N8N_WEBHOOK_URL: Optional[str] = None
    N8N_API_KEY: Optional[str] = None
    N8N_CALLBACK_ENABLED: bool = True

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 3600  # 1 hour in seconds

    # Retry Settings
    MAX_RETRY_ATTEMPTS: int = 3
    RETRY_DELAY: int = 5  # seconds
    RETRY_BACKOFF: float = 2.0  # exponential backoff multiplier

    # Logging Settings
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>"
    LOG_ROTATION: str = "100 MB"
    LOG_RETENTION: str = "30 days"

    # Analytics Settings
    ANALYTICS_ENABLED: bool = True
    ANALYTICS_TRACK_ENGAGEMENT: bool = True
    ANALYTICS_TRACK_CLICKS: bool = True

    # Security Settings
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ENCRYPTION_KEY: Optional[str] = None

    # Notification Settings
    SLACK_WEBHOOK_URL: Optional[str] = None
    EMAIL_NOTIFICATIONS: bool = False
    EMAIL_HOST: Optional[str] = None
    EMAIL_PORT: Optional[int] = None
    EMAIL_USER: Optional[str] = None
    EMAIL_PASSWORD: Optional[str] = None

    # Feature Flags
    ENABLE_LINKEDIN: bool = True
    ENABLE_TWITTER: bool = True
    ENABLE_INSTAGRAM: bool = True
    ENABLE_FACEBOOK: bool = True
    ENABLE_YOUTUBE: bool = True
    ENABLE_TIKTOK: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Create singleton instance
settings = Settings()

# Ensure storage directories exist
settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
settings.MEDIA_DIR.mkdir(parents=True, exist_ok=True)
settings.SESSION_DIR.mkdir(parents=True, exist_ok=True)
settings.LOG_DIR.mkdir(parents=True, exist_ok=True)
