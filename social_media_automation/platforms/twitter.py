"""
Twitter/X platform automation
"""
from typing import Optional, List
from pathlib import Path

from platforms import BasePlatform, PostResult
from utils.helpers import human_delay
from content_processor.text_formatter import text_formatter
from content_processor.image_optimizer import image_optimizer
from loguru import logger


class TwitterPlatform(BasePlatform):
    """Twitter/X automation platform"""

    async def create_post(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        is_thread: bool = False,
        **kwargs
    ) -> PostResult:
        """Create a Twitter post"""
        try:
            logger.info("Creating Twitter post")

            if is_thread and text:
                return await self._create_thread(text, media, **kwargs)
            else:
                return await self._create_tweet(text, media, **kwargs)

        except Exception as e:
            logger.error(f"Failed to create Twitter post: {e}")
            await self.take_screenshot("twitter_error.png")
            return PostResult(
                success=False,
                error=str(e),
                platform="twitter"
            )

    async def _create_tweet(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        **kwargs
    ) -> PostResult:
        """Create a single tweet"""
        try:
            # Navigate to Twitter home
            await self.page.goto("https://twitter.com/home", wait_until="networkidle")
            await human_delay(2, 3)

            # Find tweet compose box
            tweet_box_selectors = [
                '[data-testid="tweetTextarea_0"]',
                'div[aria-label="Tweet text"]',
                'div[role="textbox"][data-testid="tweetTextarea_0"]'
            ]

            tweet_box = None
            for selector in tweet_box_selectors:
                try:
                    tweet_box = self.page.locator(selector).first()
                    if await tweet_box.is_visible():
                        break
                except:
                    continue

            if not tweet_box:
                raise Exception("Could not find tweet compose box")

            # Click on tweet box
            await tweet_box.click()
            await human_delay(1, 2)

            # Format text for Twitter
            if text:
                formatted_text = text_formatter.format_for_platform(text, "twitter")

                # Type text
                await tweet_box.fill(formatted_text)
                await human_delay(1, 2)

            # Upload media if provided
            if media:
                await self._upload_media(media)

            await human_delay(1, 2)

            # Click Tweet button
            tweet_button_selectors = [
                '[data-testid="tweetButtonInline"]',
                '[data-testid="tweetButton"]',
                'div[data-testid="tweetButton"]'
            ]

            tweeted = False
            for selector in tweet_button_selectors:
                try:
                    await self.page.click(selector, timeout=5000)
                    tweeted = True
                    break
                except:
                    continue

            if not tweeted:
                raise Exception("Could not find Tweet button")

            # Wait for tweet to be posted
            await human_delay(3, 5)

            # Try to get tweet URL
            tweet_url = await self._get_latest_tweet_url()

            logger.info("Twitter post created successfully")

            return PostResult(
                success=True,
                post_url=tweet_url,
                platform="twitter",
                metadata={"type": "tweet", "has_media": bool(media)}
            )

        except Exception as e:
            logger.error(f"Failed to create tweet: {e}")
            raise

    async def _upload_media(self, media_paths: List[str]):
        """Upload media to tweet"""
        try:
            # Find media upload input
            media_input = self.page.locator('input[data-testid="fileInput"]')

            # Optimize media for Twitter
            optimized_media = []
            for media_path in media_paths[:4]:  # Twitter allows max 4 images
                if media_path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                    optimized = image_optimizer.optimize_for_platform(
                        media_path,
                        "twitter"
                    )
                    optimized_media.append(optimized)
                else:
                    optimized_media.append(media_path)

            # Upload files
            await media_input.set_input_files(optimized_media)

            # Wait for upload to complete
            await human_delay(3, 5)

            # Wait for media preview to appear
            await self.page.wait_for_selector('[data-testid="attachments"]', timeout=10000)

            logger.info(f"Uploaded {len(optimized_media)} media files to Twitter")

        except Exception as e:
            logger.error(f"Failed to upload media to Twitter: {e}")
            raise

    async def _create_thread(
        self,
        text: str,
        media: Optional[List[str]] = None,
        **kwargs
    ) -> PostResult:
        """Create a Twitter thread"""
        try:
            # Split text into thread tweets
            thread_tweets = text_formatter.create_thread(text, platform="twitter")

            logger.info(f"Creating Twitter thread with {len(thread_tweets)} tweets")

            # Navigate to Twitter home
            await self.page.goto("https://twitter.com/home", wait_until="networkidle")
            await human_delay(2, 3)

            # Click on tweet box
            tweet_box = self.page.locator('[data-testid="tweetTextarea_0"]').first()
            await tweet_box.click()
            await human_delay(1, 2)

            # Type first tweet
            await tweet_box.fill(thread_tweets[0])
            await human_delay(1, 2)

            # Upload media to first tweet if provided
            if media:
                await self._upload_media(media[:1])
                await human_delay(2, 3)

            # Add remaining tweets
            for i, tweet_text in enumerate(thread_tweets[1:], 1):
                # Click add thread button
                add_thread_button = self.page.locator('[data-testid="addButton"]')
                await add_thread_button.click()
                await human_delay(1, 2)

                # Find the new tweet box
                new_tweet_box = self.page.locator(f'[data-testid="tweetTextarea_{i}"]')
                await new_tweet_box.fill(tweet_text)
                await human_delay(1, 2)

            # Click Tweet all button
            await self.page.click('[data-testid="tweetButton"]')

            await human_delay(3, 5)

            logger.info("Twitter thread created successfully")

            return PostResult(
                success=True,
                platform="twitter",
                metadata={"type": "thread", "tweet_count": len(thread_tweets)}
            )

        except Exception as e:
            logger.error(f"Failed to create Twitter thread: {e}")
            raise

    async def _get_latest_tweet_url(self) -> Optional[str]:
        """Get URL of the latest tweet"""
        try:
            # Navigate to profile
            await self.page.goto("https://twitter.com/home", wait_until="networkidle")
            await human_delay(2, 3)

            # Click on profile
            profile_button = self.page.locator('[data-testid="AppTabBar_Profile_Link"]')
            await profile_button.click()
            await human_delay(2, 3)

            # Find first tweet link
            tweet_links = self.page.locator('a[href*="/status/"]')

            if await tweet_links.count() > 0:
                first_tweet = tweet_links.first()
                tweet_url = await first_tweet.get_attribute('href')

                if tweet_url:
                    return f"https://twitter.com{tweet_url}" if not tweet_url.startswith('http') else tweet_url

            return None

        except Exception as e:
            logger.warning(f"Could not get latest tweet URL: {e}")
            return None

    async def retweet(self, tweet_url: str, with_comment: Optional[str] = None) -> bool:
        """Retweet or quote tweet"""
        try:
            # Navigate to tweet
            await self.page.goto(tweet_url, wait_until="networkidle")
            await human_delay(2, 3)

            if with_comment:
                # Quote tweet
                await self.page.click('[data-testid="retweet"]')
                await human_delay(0.5, 1)

                await self.page.click('text="Quote Tweet"')
                await human_delay(1, 2)

                # Add comment
                comment_box = self.page.locator('[data-testid="tweetTextarea_0"]')
                await comment_box.fill(with_comment)
                await human_delay(1, 2)

                # Click Tweet button
                await self.page.click('[data-testid="tweetButton"]')
            else:
                # Simple retweet
                await self.page.click('[data-testid="retweet"]')
                await human_delay(0.5, 1)

                await self.page.click('[data-testid="retweetConfirm"]')

            await human_delay(2, 3)

            logger.info(f"Retweeted: {tweet_url}")
            return True

        except Exception as e:
            logger.error(f"Failed to retweet: {e}")
            return False

    async def like_tweet(self, tweet_url: str) -> bool:
        """Like a tweet"""
        try:
            # Navigate to tweet
            await self.page.goto(tweet_url, wait_until="networkidle")
            await human_delay(2, 3)

            # Click like button
            like_button = self.page.locator('[data-testid="like"]')
            await like_button.click()

            await human_delay(1, 2)

            logger.info(f"Liked tweet: {tweet_url}")
            return True

        except Exception as e:
            logger.error(f"Failed to like tweet: {e}")
            return False


# Export
__all__ = ['TwitterPlatform']
