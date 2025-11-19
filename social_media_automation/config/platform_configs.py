"""
Platform-specific configurations and specifications
"""
from typing import Dict, List, Tuple
from dataclasses import dataclass


@dataclass
class ImageSpec:
    """Image specifications for a platform"""
    min_width: int
    min_height: int
    max_width: int
    max_height: int
    aspect_ratios: List[Tuple[int, int]]
    max_size_mb: float
    formats: List[str]


@dataclass
class VideoSpec:
    """Video specifications for a platform"""
    min_duration: int  # seconds
    max_duration: int  # seconds
    max_size_mb: float
    formats: List[str]
    recommended_resolution: Tuple[int, int]
    aspect_ratios: List[Tuple[int, int]]
    min_fps: int
    max_fps: int


@dataclass
class TextSpec:
    """Text specifications for a platform"""
    max_length: int
    max_hashtags: int
    max_mentions: int
    supports_markdown: bool
    supports_links: bool


class PlatformConfigs:
    """Platform-specific configurations"""

    LINKEDIN = {
        "name": "LinkedIn",
        "base_url": "https://www.linkedin.com",
        "login_url": "https://www.linkedin.com/login",
        "image_spec": ImageSpec(
            min_width=200,
            min_height=200,
            max_width=7680,
            max_height=4320,
            aspect_ratios=[(1, 1), (16, 9), (4, 5)],
            max_size_mb=10,
            formats=["jpg", "jpeg", "png", "gif"]
        ),
        "video_spec": VideoSpec(
            min_duration=3,
            max_duration=600,  # 10 minutes
            max_size_mb=5120,  # 5GB
            formats=["mp4", "mov", "avi"],
            recommended_resolution=(1920, 1080),
            aspect_ratios=[(16, 9), (1, 1), (9, 16)],
            min_fps=24,
            max_fps=60
        ),
        "text_spec": TextSpec(
            max_length=3000,
            max_hashtags=30,
            max_mentions=50,
            supports_markdown=False,
            supports_links=True
        ),
        "rate_limits": {
            "posts_per_day": 50,
            "comments_per_hour": 100,
            "connection_requests_per_day": 100
        }
    }

    TWITTER = {
        "name": "Twitter/X",
        "base_url": "https://twitter.com",
        "login_url": "https://twitter.com/i/flow/login",
        "image_spec": ImageSpec(
            min_width=600,
            min_height=335,
            max_width=4096,
            max_height=4096,
            aspect_ratios=[(16, 9), (1, 1), (4, 5)],
            max_size_mb=5,
            formats=["jpg", "jpeg", "png", "gif", "webp"]
        ),
        "video_spec": VideoSpec(
            min_duration=0.5,
            max_duration=140,  # 2:20 minutes
            max_size_mb=512,
            formats=["mp4", "mov"],
            recommended_resolution=(1920, 1080),
            aspect_ratios=[(16, 9), (1, 1), (9, 16)],
            min_fps=24,
            max_fps=60
        ),
        "text_spec": TextSpec(
            max_length=280,
            max_hashtags=10,
            max_mentions=50,
            supports_markdown=False,
            supports_links=True
        ),
        "rate_limits": {
            "tweets_per_day": 500,
            "retweets_per_hour": 200,
            "likes_per_hour": 1000
        }
    }

    INSTAGRAM = {
        "name": "Instagram",
        "base_url": "https://www.instagram.com",
        "login_url": "https://www.instagram.com/accounts/login/",
        "image_spec": ImageSpec(
            min_width=320,
            min_height=320,
            max_width=1440,
            max_height=1800,
            aspect_ratios=[(1, 1), (4, 5), (16, 9)],
            max_size_mb=8,
            formats=["jpg", "jpeg", "png"]
        ),
        "video_spec": VideoSpec(
            min_duration=3,
            max_duration=60,  # Feed posts
            max_size_mb=100,
            formats=["mp4", "mov"],
            recommended_resolution=(1080, 1920),
            aspect_ratios=[(9, 16), (1, 1), (4, 5)],
            min_fps=23,
            max_fps=60
        ),
        "text_spec": TextSpec(
            max_length=2200,
            max_hashtags=30,
            max_mentions=30,
            supports_markdown=False,
            supports_links=True
        ),
        "rate_limits": {
            "posts_per_day": 25,
            "stories_per_day": 100,
            "comments_per_hour": 60,
            "likes_per_hour": 350
        },
        "reel_spec": VideoSpec(
            min_duration=3,
            max_duration=90,
            max_size_mb=1024,  # 1GB
            formats=["mp4", "mov"],
            recommended_resolution=(1080, 1920),
            aspect_ratios=[(9, 16)],
            min_fps=23,
            max_fps=60
        )
    }

    FACEBOOK = {
        "name": "Facebook",
        "base_url": "https://www.facebook.com",
        "login_url": "https://www.facebook.com/login",
        "image_spec": ImageSpec(
            min_width=200,
            min_height=200,
            max_width=2048,
            max_height=2048,
            aspect_ratios=[(16, 9), (1, 1), (4, 5)],
            max_size_mb=10,
            formats=["jpg", "jpeg", "png", "gif", "bmp"]
        ),
        "video_spec": VideoSpec(
            min_duration=1,
            max_duration=240,  # 4 minutes
            max_size_mb=10240,  # 10GB
            formats=["mp4", "mov", "avi"],
            recommended_resolution=(1920, 1080),
            aspect_ratios=[(16, 9), (9, 16), (1, 1)],
            min_fps=24,
            max_fps=60
        ),
        "text_spec": TextSpec(
            max_length=63206,
            max_hashtags=30,
            max_mentions=50,
            supports_markdown=False,
            supports_links=True
        ),
        "rate_limits": {
            "posts_per_day": 50,
            "comments_per_hour": 100,
            "group_posts_per_day": 25
        }
    }

    YOUTUBE = {
        "name": "YouTube",
        "base_url": "https://www.youtube.com",
        "login_url": "https://accounts.google.com/signin",
        "video_spec": VideoSpec(
            min_duration=1,
            max_duration=43200,  # 12 hours
            max_size_mb=256000,  # 256GB
            formats=["mp4", "mov", "avi", "flv", "wmv", "webm"],
            recommended_resolution=(1920, 1080),
            aspect_ratios=[(16, 9), (9, 16), (1, 1)],
            min_fps=24,
            max_fps=60
        ),
        "text_spec": TextSpec(
            max_length=5000,  # Description
            max_hashtags=15,
            max_mentions=0,
            supports_markdown=False,
            supports_links=True
        ),
        "title_max_length": 100,
        "tags_max_count": 500,
        "shorts_spec": VideoSpec(
            min_duration=1,
            max_duration=60,
            max_size_mb=256000,
            formats=["mp4", "mov"],
            recommended_resolution=(1080, 1920),
            aspect_ratios=[(9, 16)],
            min_fps=24,
            max_fps=60
        ),
        "rate_limits": {
            "uploads_per_day": 100
        }
    }

    TIKTOK = {
        "name": "TikTok",
        "base_url": "https://www.tiktok.com",
        "login_url": "https://www.tiktok.com/login",
        "video_spec": VideoSpec(
            min_duration=3,
            max_duration=600,  # 10 minutes
            max_size_mb=4096,  # 4GB
            formats=["mp4", "mov", "avi", "webm"],
            recommended_resolution=(1080, 1920),
            aspect_ratios=[(9, 16)],
            min_fps=23,
            max_fps=60
        ),
        "text_spec": TextSpec(
            max_length=2200,
            max_hashtags=30,
            max_mentions=20,
            supports_markdown=False,
            supports_links=False
        ),
        "rate_limits": {
            "posts_per_day": 10,
            "comments_per_hour": 50,
            "likes_per_hour": 500
        }
    }

    @classmethod
    def get_platform_config(cls, platform: str) -> Dict:
        """Get configuration for a specific platform"""
        platform_map = {
            "linkedin": cls.LINKEDIN,
            "twitter": cls.TWITTER,
            "x": cls.TWITTER,
            "instagram": cls.INSTAGRAM,
            "facebook": cls.FACEBOOK,
            "youtube": cls.YOUTUBE,
            "tiktok": cls.TIKTOK
        }
        return platform_map.get(platform.lower())

    @classmethod
    def get_all_platforms(cls) -> List[str]:
        """Get list of all supported platforms"""
        return ["linkedin", "twitter", "instagram", "facebook", "youtube", "tiktok"]


# Export platform configs instance
platform_configs = PlatformConfigs()
