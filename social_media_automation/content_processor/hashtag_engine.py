"""
Hashtag research and optimization engine
"""
import re
from typing import List, Dict, Optional
from collections import Counter
import json
from pathlib import Path

from config.settings import settings
from utils.helpers import extract_hashtags
from loguru import logger


class HashtagEngine:
    """Generate, research, and optimize hashtags for social media"""

    def __init__(self):
        self.hashtag_db_file = settings.STORAGE_DIR / "hashtag_database.json"
        self.hashtag_performance = self._load_hashtag_database()

    def _load_hashtag_database(self) -> Dict:
        """Load hashtag performance database"""
        try:
            if self.hashtag_db_file.exists():
                with open(self.hashtag_db_file, 'r') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            logger.error(f"Failed to load hashtag database: {e}")
            return {}

    def _save_hashtag_database(self):
        """Save hashtag performance database"""
        try:
            with open(self.hashtag_db_file, 'w') as f:
                json.dump(self.hashtag_performance, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save hashtag database: {e}")

    def generate_hashtags(
        self,
        text: str,
        platform: str = "twitter",
        count: int = 5,
        include_trending: bool = True
    ) -> List[str]:
        """Generate relevant hashtags from text content"""
        try:
            # Extract keywords from text
            keywords = self._extract_keywords(text)

            # Convert keywords to hashtags
            hashtags = [self._create_hashtag(keyword) for keyword in keywords]

            # Add platform-specific trending hashtags
            if include_trending:
                trending = self._get_trending_hashtags(platform, count // 2)
                hashtags.extend(trending)

            # Remove duplicates and limit count
            unique_hashtags = list(dict.fromkeys(hashtags))[:count]

            return unique_hashtags

        except Exception as e:
            logger.error(f"Failed to generate hashtags: {e}")
            return []

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text using simple NLP"""
        try:
            from textblob import TextBlob

            # Remove URLs, mentions, existing hashtags
            clean_text = re.sub(r'http\S+|@\w+|#\w+', '', text)

            # Extract noun phrases
            blob = TextBlob(clean_text)
            noun_phrases = blob.noun_phrases

            # Get individual words and filter
            words = clean_text.lower().split()

            # Common words to exclude
            stopwords = {
                'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
                'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
                'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this',
                'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'
            }

            keywords = [
                word for word in words
                if len(word) > 3 and word not in stopwords and word.isalpha()
            ]

            # Combine noun phrases and keywords
            all_keywords = list(noun_phrases) + keywords

            # Get most common
            keyword_counts = Counter(all_keywords)
            top_keywords = [kw for kw, count in keyword_counts.most_common(10)]

            return top_keywords

        except Exception as e:
            logger.warning(f"Failed to extract keywords with NLP, using simple extraction: {e}")
            return self._simple_keyword_extraction(text)

    def _simple_keyword_extraction(self, text: str) -> List[str]:
        """Simple keyword extraction without NLP libraries"""
        # Remove URLs, mentions, existing hashtags
        clean_text = re.sub(r'http\S+|@\w+|#\w+', '', text)

        # Split into words
        words = clean_text.lower().split()

        # Filter out short words and common words
        stopwords = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were'
        }

        keywords = [
            word.strip('.,!?;:()[]{}') for word in words
            if len(word) > 3 and word not in stopwords
        ]

        # Get most common
        keyword_counts = Counter(keywords)
        return [kw for kw, count in keyword_counts.most_common(10)]

    def _create_hashtag(self, keyword: str) -> str:
        """Convert keyword to hashtag format"""
        # Remove special characters
        hashtag = re.sub(r'[^a-zA-Z0-9]', '', keyword)

        # Capitalize first letter of each word (CamelCase for multi-word)
        words = hashtag.split()
        if len(words) > 1:
            hashtag = ''.join(word.capitalize() for word in words)
        else:
            hashtag = hashtag.capitalize()

        return hashtag

    def _get_trending_hashtags(self, platform: str, count: int = 5) -> List[str]:
        """Get trending hashtags for platform (mock data for now)"""
        # In production, this would call platform APIs or web scraping
        # For now, return popular general hashtags by platform

        trending_by_platform = {
            "twitter": [
                "TechNews", "AI", "MachineLearning", "Startup", "Innovation",
                "Technology", "Business", "Marketing", "SocialMedia", "Digital"
            ],
            "instagram": [
                "InstaGood", "PhotoOfTheDay", "InstaDaily", "PicOfTheDay",
                "Love", "Beautiful", "Happy", "Fashion", "Style", "Travel"
            ],
            "linkedin": [
                "Leadership", "Career", "Business", "Innovation", "Technology",
                "Marketing", "Sales", "Entrepreneurship", "Success", "Growth"
            ],
            "facebook": [
                "Community", "Family", "Friends", "Life", "Love",
                "Happy", "Blessed", "Grateful", "Thankful", "Joy"
            ],
            "tiktok": [
                "ForYou", "FYP", "Viral", "Trending", "Challenge",
                "Dance", "Comedy", "Tutorial", "LifeHack", "DIY"
            ],
            "youtube": [
                "Tutorial", "HowTo", "Review", "Vlog", "Gaming",
                "Music", "Comedy", "Entertainment", "Education", "Tech"
            ]
        }

        platform_trending = trending_by_platform.get(platform.lower(), [])
        return platform_trending[:count]

    def optimize_hashtags(
        self,
        hashtags: List[str],
        platform: str,
        max_hashtags: int = 10,
        prioritize_performance: bool = True
    ) -> List[str]:
        """Optimize hashtag selection based on performance data"""
        try:
            if not hashtags:
                return []

            # Get performance scores for each hashtag
            scored_hashtags = []

            for hashtag in hashtags:
                score = self._get_hashtag_score(hashtag, platform)
                scored_hashtags.append((hashtag, score))

            # Sort by score if prioritizing performance
            if prioritize_performance:
                scored_hashtags.sort(key=lambda x: x[1], reverse=True)

            # Return top hashtags
            optimized = [tag for tag, score in scored_hashtags[:max_hashtags]]

            return optimized

        except Exception as e:
            logger.error(f"Failed to optimize hashtags: {e}")
            return hashtags[:max_hashtags]

    def _get_hashtag_score(self, hashtag: str, platform: str) -> float:
        """Get performance score for a hashtag"""
        platform_key = f"{platform}_{hashtag.lower()}"

        if platform_key in self.hashtag_performance:
            data = self.hashtag_performance[platform_key]
            # Calculate score based on engagement metrics
            score = (
                data.get("impressions", 0) * 0.1 +
                data.get("engagements", 0) * 1.0 +
                data.get("clicks", 0) * 2.0
            ) / max(data.get("uses", 1), 1)
            return score

        # Default score for unknown hashtags
        return 1.0

    def track_hashtag_performance(
        self,
        hashtag: str,
        platform: str,
        impressions: int = 0,
        engagements: int = 0,
        clicks: int = 0
    ):
        """Track hashtag performance metrics"""
        try:
            platform_key = f"{platform}_{hashtag.lower()}"

            if platform_key not in self.hashtag_performance:
                self.hashtag_performance[platform_key] = {
                    "uses": 0,
                    "impressions": 0,
                    "engagements": 0,
                    "clicks": 0
                }

            data = self.hashtag_performance[platform_key]
            data["uses"] += 1
            data["impressions"] += impressions
            data["engagements"] += engagements
            data["clicks"] += clicks

            self._save_hashtag_database()

            logger.info(f"Tracked performance for #{hashtag} on {platform}")

        except Exception as e:
            logger.error(f"Failed to track hashtag performance: {e}")

    def get_hashtag_suggestions(
        self,
        base_hashtag: str,
        count: int = 5
    ) -> List[str]:
        """Get related hashtag suggestions"""
        # In production, this would use ML or API
        # For now, generate variations

        suggestions = []

        # Add variations
        variations = [
            base_hashtag,
            f"{base_hashtag}Tips",
            f"{base_hashtag}Hacks",
            f"{base_hashtag}Ideas",
            f"{base_hashtag}Inspiration",
            f"Best{base_hashtag}",
            f"{base_hashtag}Community",
            f"{base_hashtag}Life",
            f"Daily{base_hashtag}",
            f"{base_hashtag}Goals",
        ]

        return variations[:count]

    def mix_hashtag_sizes(
        self,
        niche_count: int = 3,
        medium_count: int = 4,
        broad_count: int = 3,
        platform: str = "instagram"
    ) -> List[str]:
        """Mix hashtags of different popularity levels for better reach"""
        # This is a strategy: use a mix of niche (low competition),
        # medium (moderate reach), and broad (high reach) hashtags

        # Mock data - in production, this would analyze hashtag popularity
        niche_hashtags = [
            "MicroInfluencer", "SmallBusiness", "LocalArtist",
            "IndieCreator", "CommunityFirst"
        ]

        medium_hashtags = [
            "ContentCreator", "DigitalMarketing", "SocialMediaTips",
            "OnlineBusiness", "CreativeEntrepreneur"
        ]

        broad_hashtags = [
            "Marketing", "Business", "Entrepreneur",
            "Success", "Motivation"
        ]

        mixed_hashtags = (
            niche_hashtags[:niche_count] +
            medium_hashtags[:medium_count] +
            broad_hashtags[:broad_count]
        )

        return mixed_hashtags

    def validate_hashtag(self, hashtag: str) -> bool:
        """Validate hashtag format"""
        # Remove # if present
        hashtag = hashtag.lstrip('#')

        # Check if valid
        # Hashtags should be alphanumeric, no spaces, no special characters
        pattern = r'^[a-zA-Z0-9_]+$'

        if not re.match(pattern, hashtag):
            return False

        # Check length (most platforms support up to 140 characters)
        if len(hashtag) > 140:
            return False

        return True

    def format_hashtags(
        self,
        hashtags: List[str],
        include_hash: bool = True,
        separator: str = " "
    ) -> str:
        """Format list of hashtags into string"""
        formatted = []

        for tag in hashtags:
            # Clean hashtag
            tag = tag.lstrip('#')

            if self.validate_hashtag(tag):
                if include_hash:
                    formatted.append(f"#{tag}")
                else:
                    formatted.append(tag)

        return separator.join(formatted)

    def analyze_hashtag_density(self, text: str) -> Dict:
        """Analyze hashtag usage in text"""
        hashtags = extract_hashtags(text)

        total_words = len(text.split())
        hashtag_count = len(hashtags)

        return {
            "total_hashtags": hashtag_count,
            "total_words": total_words,
            "density": (hashtag_count / total_words * 100) if total_words > 0 else 0,
            "hashtags": hashtags
        }


# Singleton instance
hashtag_engine = HashtagEngine()
