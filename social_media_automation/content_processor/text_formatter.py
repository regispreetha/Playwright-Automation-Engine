"""
Text formatting and processing for social media platforms
"""
import re
from typing import Optional, List, Dict
import emoji

from config.platform_configs import platform_configs
from utils.helpers import truncate_text, extract_hashtags, extract_mentions, extract_urls
from loguru import logger


class TextFormatter:
    """Format and optimize text content for social media platforms"""

    def format_for_platform(
        self,
        text: str,
        platform: str,
        include_hashtags: bool = True,
        include_mentions: bool = True,
        include_links: bool = True
    ) -> str:
        """Format text according to platform requirements"""
        try:
            # Get platform config
            platform_config = platform_configs.get_platform_config(platform)
            if not platform_config:
                raise ValueError(f"Platform {platform} not supported")

            text_spec = platform_config.get("text_spec")

            # Clean text
            formatted_text = self._clean_text(text)

            # Handle hashtags
            if not include_hashtags:
                formatted_text = self._remove_hashtags(formatted_text)
            elif text_spec.max_hashtags:
                formatted_text = self._limit_hashtags(formatted_text, text_spec.max_hashtags)

            # Handle mentions
            if not include_mentions:
                formatted_text = self._remove_mentions(formatted_text)
            elif text_spec.max_mentions:
                formatted_text = self._limit_mentions(formatted_text, text_spec.max_mentions)

            # Handle links
            if not include_links and not text_spec.supports_links:
                formatted_text = self._remove_urls(formatted_text)

            # Truncate to max length
            if len(formatted_text) > text_spec.max_length:
                formatted_text = truncate_text(formatted_text, text_spec.max_length)

            # Platform-specific formatting
            if platform.lower() == "linkedin":
                formatted_text = self._format_linkedin(formatted_text)
            elif platform.lower() in ["twitter", "x"]:
                formatted_text = self._format_twitter(formatted_text)
            elif platform.lower() == "instagram":
                formatted_text = self._format_instagram(formatted_text)

            return formatted_text

        except Exception as e:
            logger.error(f"Failed to format text for {platform}: {e}")
            raise

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove leading/trailing whitespace
        text = text.strip()
        # Normalize line breaks
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        return text

    def _remove_hashtags(self, text: str) -> str:
        """Remove all hashtags from text"""
        return re.sub(r'#\w+', '', text).strip()

    def _limit_hashtags(self, text: str, max_hashtags: int) -> str:
        """Limit number of hashtags in text"""
        hashtags = extract_hashtags(text)

        if len(hashtags) <= max_hashtags:
            return text

        # Keep only first max_hashtags
        hashtags_to_remove = hashtags[max_hashtags:]

        for hashtag in hashtags_to_remove:
            text = text.replace(f'#{hashtag}', '', 1)

        return self._clean_text(text)

    def _remove_mentions(self, text: str) -> str:
        """Remove all mentions from text"""
        return re.sub(r'@\w+', '', text).strip()

    def _limit_mentions(self, text: str, max_mentions: int) -> str:
        """Limit number of mentions in text"""
        mentions = extract_mentions(text)

        if len(mentions) <= max_mentions:
            return text

        # Keep only first max_mentions
        mentions_to_remove = mentions[max_mentions:]

        for mention in mentions_to_remove:
            text = text.replace(f'@{mention}', '', 1)

        return self._clean_text(text)

    def _remove_urls(self, text: str) -> str:
        """Remove all URLs from text"""
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        return re.sub(url_pattern, '', text).strip()

    def _format_linkedin(self, text: str) -> str:
        """Apply LinkedIn-specific formatting"""
        # LinkedIn supports line breaks well
        # Add extra line break after hashtags for better visibility
        lines = text.split('\n')
        formatted_lines = []

        for line in lines:
            if line.strip().startswith('#'):
                # This is a hashtag line, ensure spacing
                formatted_lines.append('')
                formatted_lines.append(line)
            else:
                formatted_lines.append(line)

        return '\n'.join(formatted_lines)

    def _format_twitter(self, text: str) -> str:
        """Apply Twitter-specific formatting"""
        # Twitter is very character-limited, so be concise
        # Ensure URLs are properly formatted
        return text

    def _format_instagram(self, text: str) -> str:
        """Apply Instagram-specific formatting"""
        # Instagram users often put hashtags at the end
        # Extract hashtags and move to end if not already there
        hashtags = extract_hashtags(text)

        if hashtags:
            # Remove hashtags from text
            text_without_hashtags = self._remove_hashtags(text)

            # Add hashtags at the end
            hashtag_string = ' '.join([f'#{tag}' for tag in hashtags])
            formatted_text = f"{text_without_hashtags}\n\n{hashtag_string}"

            return formatted_text

        return text

    def create_thread(
        self,
        text: str,
        platform: str = "twitter",
        numbering: bool = True
    ) -> List[str]:
        """Split long text into thread posts"""
        try:
            platform_config = platform_configs.get_platform_config(platform)
            text_spec = platform_config.get("text_spec")

            max_length = text_spec.max_length

            # Reserve space for numbering (e.g., "1/5 ")
            if numbering:
                max_length -= 10

            # Split into sentences
            sentences = re.split(r'(?<=[.!?])\s+', text)

            tweets = []
            current_tweet = ""

            for sentence in sentences:
                if len(current_tweet) + len(sentence) + 1 <= max_length:
                    current_tweet += (" " if current_tweet else "") + sentence
                else:
                    if current_tweet:
                        tweets.append(current_tweet)
                    current_tweet = sentence

            if current_tweet:
                tweets.append(current_tweet)

            # Add numbering
            if numbering and len(tweets) > 1:
                total = len(tweets)
                tweets = [f"{i+1}/{total} {tweet}" for i, tweet in enumerate(tweets)]

            return tweets

        except Exception as e:
            logger.error(f"Failed to create thread: {e}")
            raise

    def add_call_to_action(
        self,
        text: str,
        cta_type: str = "link",
        cta_text: Optional[str] = None
    ) -> str:
        """Add call-to-action to text"""
        cta_templates = {
            "link": "🔗 Learn more:",
            "comment": "💬 What do you think? Comment below!",
            "share": "🔄 Share this with someone who needs to see it!",
            "like": "❤️ Like if you agree!",
            "follow": "👉 Follow for more!",
            "subscribe": "🔔 Subscribe for updates!",
            "download": "⬇️ Download now:",
            "signup": "✅ Sign up today:",
        }

        cta = cta_text or cta_templates.get(cta_type, "")

        if cta:
            return f"{text}\n\n{cta}"

        return text

    def optimize_hashtags(
        self,
        text: str,
        platform: str,
        max_hashtags: Optional[int] = None
    ) -> str:
        """Optimize hashtag usage for platform"""
        platform_config = platform_configs.get_platform_config(platform)
        text_spec = platform_config.get("text_spec")

        if max_hashtags is None:
            max_hashtags = text_spec.max_hashtags

        # Extract existing hashtags
        existing_hashtags = extract_hashtags(text)

        # Limit if needed
        if len(existing_hashtags) > max_hashtags:
            return self._limit_hashtags(text, max_hashtags)

        return text

    def emojify(
        self,
        text: str,
        sentiment: str = "positive"
    ) -> str:
        """Add relevant emojis to text based on sentiment"""
        emoji_map = {
            "positive": ["✨", "🎉", "💪", "🚀", "⭐", "🔥"],
            "neutral": ["📊", "💡", "🔍", "📈", "💼", "🎯"],
            "negative": ["⚠️", "❌", "😔", "💔"],
            "question": ["🤔", "❓", "💭"],
            "celebrate": ["🎊", "🥳", "🎈", "🏆", "👏"],
        }

        emojis = emoji_map.get(sentiment, emoji_map["neutral"])

        # Add emoji at the beginning or end randomly
        import random
        selected_emoji = random.choice(emojis)

        # Add at the beginning
        return f"{selected_emoji} {text}"

    def convert_to_plain_text(self, html: str) -> str:
        """Convert HTML to plain text"""
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, 'html.parser')
        return soup.get_text()

    def normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace in text"""
        # Replace multiple spaces with single space
        text = re.sub(r' +', ' ', text)
        # Replace multiple line breaks with max 2
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def extract_summary(
        self,
        text: str,
        max_length: int = 100,
        preserve_hashtags: bool = True
    ) -> str:
        """Extract summary from longer text"""
        # Get first sentence or first max_length characters
        sentences = re.split(r'[.!?]', text)
        summary = sentences[0] if sentences else text

        if len(summary) > max_length:
            summary = truncate_text(summary, max_length)

        if preserve_hashtags:
            hashtags = extract_hashtags(text)
            if hashtags:
                # Add top 3 hashtags
                top_hashtags = ' '.join([f'#{tag}' for tag in hashtags[:3]])
                summary = f"{summary} {top_hashtags}"

        return summary


# Singleton instance
text_formatter = TextFormatter()
