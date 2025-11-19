"""
Helper utilities for the social media automation system
"""
import asyncio
import random
import hashlib
import uuid
from typing import Optional, Union, List
from datetime import datetime, timedelta
import re
from pathlib import Path

from browser_manager.stealth_config import StealthConfig


def get_random_user_agent(mobile: bool = False) -> str:
    """Get a random user agent string"""
    stealth_config = StealthConfig()

    if mobile:
        agents = stealth_config.get_mobile_user_agents()
    else:
        agents = stealth_config.get_desktop_user_agents()

    return random.choice(agents)


def get_random_viewport(mobile: bool = False) -> dict:
    """Get a random viewport size"""
    stealth_config = StealthConfig()

    if mobile:
        viewports = stealth_config.get_mobile_viewport_sizes()
    else:
        viewports = stealth_config.get_viewport_sizes()

    return random.choice(viewports)


async def human_delay(min_delay: float = 0.5, max_delay: float = 2.0):
    """Add a human-like random delay"""
    delay = random.uniform(min_delay, max_delay)
    await asyncio.sleep(delay)


def generate_unique_id(prefix: str = "") -> str:
    """Generate a unique identifier"""
    unique_id = str(uuid.uuid4())
    if prefix:
        return f"{prefix}_{unique_id}"
    return unique_id


def hash_string(text: str, algorithm: str = "sha256") -> str:
    """Hash a string using specified algorithm"""
    hash_obj = hashlib.new(algorithm)
    hash_obj.update(text.encode("utf-8"))
    return hash_obj.hexdigest()


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """Truncate text to maximum length with suffix"""
    if len(text) <= max_length:
        return text

    truncate_at = max_length - len(suffix)
    return text[:truncate_at] + suffix


def extract_hashtags(text: str) -> List[str]:
    """Extract hashtags from text"""
    pattern = r"#(\w+)"
    return re.findall(pattern, text)


def extract_mentions(text: str, platform: str = "twitter") -> List[str]:
    """Extract mentions from text based on platform"""
    if platform.lower() in ["twitter", "x", "instagram"]:
        pattern = r"@(\w+)"
    elif platform.lower() == "linkedin":
        pattern = r"@\[([^\]]+)\]"
    else:
        pattern = r"@(\w+)"

    return re.findall(pattern, text)


def extract_urls(text: str) -> List[str]:
    """Extract URLs from text"""
    pattern = r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
    return re.findall(pattern, text)


def format_timestamp(dt: Optional[datetime] = None, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format datetime to string"""
    if dt is None:
        dt = datetime.now()
    return dt.strftime(format_str)


def parse_timestamp(timestamp_str: str, format_str: str = "%Y-%m-%d %H:%M:%S") -> datetime:
    """Parse string to datetime"""
    return datetime.strptime(timestamp_str, format_str)


def calculate_reading_time(text: str, words_per_minute: int = 200) -> int:
    """Calculate estimated reading time in seconds"""
    word_count = len(text.split())
    minutes = word_count / words_per_minute
    return int(minutes * 60)


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to remove invalid characters"""
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    # Replace spaces with underscores
    filename = filename.replace(' ', '_')
    # Limit length
    max_length = 255
    if len(filename) > max_length:
        name, ext = Path(filename).stem, Path(filename).suffix
        filename = name[:max_length - len(ext)] + ext

    return filename


def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


def validate_email(email: str) -> bool:
    """Validate email address format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_url(url: str) -> bool:
    """Validate URL format"""
    pattern = r'^https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&/=]*)$'
    return bool(re.match(pattern, url))


def generate_slug(text: str, max_length: int = 50) -> str:
    """Generate URL-friendly slug from text"""
    # Convert to lowercase
    slug = text.lower()
    # Replace spaces and special characters with hyphens
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    # Limit length
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip('-')

    return slug


def chunk_list(lst: List, chunk_size: int) -> List[List]:
    """Split list into chunks of specified size"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def calculate_percentage(part: Union[int, float], total: Union[int, float]) -> float:
    """Calculate percentage"""
    if total == 0:
        return 0.0
    return (part / total) * 100


def time_until(target_time: datetime) -> timedelta:
    """Calculate time until target datetime"""
    now = datetime.now()
    return target_time - now


def is_business_hours(
    timezone: str = "America/New_York",
    start_hour: int = 9,
    end_hour: int = 17
) -> bool:
    """Check if current time is within business hours"""
    from pytz import timezone as tz

    local_tz = tz(timezone)
    now = datetime.now(local_tz)

    return start_hour <= now.hour < end_hour and now.weekday() < 5


def get_optimal_posting_times(platform: str, timezone: str = "America/New_York") -> List[datetime]:
    """Get optimal posting times for a platform based on research"""

    optimal_hours = {
        "linkedin": [7, 8, 12, 17, 18],  # Early morning, lunch, evening
        "twitter": [8, 12, 17, 21],       # Morning, lunch, evening, night
        "instagram": [6, 11, 13, 19, 20], # Morning, midday, evening
        "facebook": [9, 13, 15],          # Mid-morning, early afternoon
        "youtube": [14, 15, 20, 21],      # Afternoon, evening
        "tiktok": [6, 10, 19, 22],        # Morning, mid-morning, evening, night
    }

    hours = optimal_hours.get(platform.lower(), [9, 12, 15, 18])

    from pytz import timezone as tz
    local_tz = tz(timezone)
    now = datetime.now(local_tz)

    times = []
    for hour in hours:
        post_time = now.replace(hour=hour, minute=0, second=0, microsecond=0)
        if post_time < now:
            post_time += timedelta(days=1)
        times.append(post_time)

    return times


def detect_language(text: str) -> str:
    """Detect language of text (simple implementation)"""
    try:
        from textblob import TextBlob
        blob = TextBlob(text)
        return blob.detect_language()
    except:
        return "en"  # Default to English


def clean_text(text: str) -> str:
    """Clean text by removing extra whitespace and special characters"""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove leading/trailing whitespace
    text = text.strip()
    return text


def count_words(text: str) -> int:
    """Count words in text"""
    return len(text.split())


def estimate_engagement_rate(likes: int, comments: int, shares: int, followers: int) -> float:
    """Estimate engagement rate based on metrics"""
    if followers == 0:
        return 0.0

    total_engagement = likes + comments + shares
    return (total_engagement / followers) * 100


def generate_short_code(length: int = 8) -> str:
    """Generate a random short code"""
    import string
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))


async def retry_async(
    func,
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """Retry an async function with exponential backoff"""
    attempt = 0
    current_delay = delay

    while attempt < max_attempts:
        try:
            return await func()
        except exceptions as e:
            attempt += 1
            if attempt >= max_attempts:
                raise e

            await asyncio.sleep(current_delay)
            current_delay *= backoff


def merge_dicts(*dicts) -> dict:
    """Merge multiple dictionaries"""
    result = {}
    for d in dicts:
        result.update(d)
    return result


def safe_dict_get(d: dict, keys: List[str], default=None):
    """Safely get nested dictionary value"""
    current = d
    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return default
    return current
