"""
LinkedIn platform automation
"""
from typing import Optional, List, Dict
from pathlib import Path

from platforms import BasePlatform, PostResult
from utils.helpers import human_delay
from content_processor.text_formatter import text_formatter
from content_processor.image_optimizer import image_optimizer
from loguru import logger


class LinkedInPlatform(BasePlatform):
    """LinkedIn automation platform"""

    async def create_post(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        post_type: str = "feed",  # feed, article, story
        **kwargs
    ) -> PostResult:
        """Create a LinkedIn post"""
        try:
            logger.info(f"Creating LinkedIn {post_type} post")

            if post_type == "feed":
                return await self._create_feed_post(text, media, **kwargs)
            elif post_type == "article":
                return await self._create_article(text, **kwargs)
            elif post_type == "story":
                return await self._create_story(media, text, **kwargs)
            else:
                raise ValueError(f"Invalid post_type: {post_type}")

        except Exception as e:
            logger.error(f"Failed to create LinkedIn post: {e}")
            await self.take_screenshot(f"linkedin_error_{post_type}.png")
            return PostResult(
                success=False,
                error=str(e),
                platform="linkedin"
            )

    async def _create_feed_post(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        **kwargs
    ) -> PostResult:
        """Create a standard LinkedIn feed post"""
        try:
            # Navigate to LinkedIn feed
            await self.page.goto("https://www.linkedin.com/feed/", wait_until="networkidle")
            await human_delay(2, 3)

            # Click "Start a post" button
            start_post_selectors = [
                'button[aria-label="Start a post"]',
                'button:has-text("Start a post")',
                '.share-box-feed-entry__trigger'
            ]

            clicked = False
            for selector in start_post_selectors:
                try:
                    await self.page.click(selector, timeout=5000)
                    clicked = True
                    break
                except:
                    continue

            if not clicked:
                raise Exception("Could not find 'Start a post' button")

            await human_delay(1, 2)

            # Wait for post modal to appear
            await self.page.wait_for_selector('.share-creation-state__text-editor', timeout=10000)

            # Format text for LinkedIn
            if text:
                formatted_text = text_formatter.format_for_platform(text, "linkedin")

                # Type text with human-like behavior
                text_editor = self.page.locator('.share-creation-state__text-editor')
                await text_editor.click()
                await human_delay(0.5, 1)

                # Type text
                await browser_manager.human_type(
                    self.page,
                    '.share-creation-state__text-editor',
                    formatted_text
                )

            await human_delay(1, 2)

            # Upload media if provided
            if media:
                await self._upload_media(media)

            # Add any additional options
            if kwargs.get('poll'):
                await self._add_poll(kwargs['poll'])

            await human_delay(1, 2)

            # Click Post button
            post_button_selectors = [
                'button[aria-label="Post"]',
                'button:has-text("Post")',
                '.share-actions__primary-action'
            ]

            posted = False
            for selector in post_button_selectors:
                try:
                    await self.page.click(selector, timeout=5000)
                    posted = True
                    break
                except:
                    continue

            if not posted:
                raise Exception("Could not find Post button")

            # Wait for post to be published
            await human_delay(3, 5)

            # Try to get post URL from recent activity
            post_url = await self._get_latest_post_url()

            logger.info("LinkedIn feed post created successfully")

            return PostResult(
                success=True,
                post_url=post_url,
                platform="linkedin",
                metadata={"type": "feed", "has_media": bool(media)}
            )

        except Exception as e:
            logger.error(f"Failed to create LinkedIn feed post: {e}")
            raise

    async def _upload_media(self, media_paths: List[str]):
        """Upload media to LinkedIn post"""
        try:
            # Click add media button
            media_button_selectors = [
                'button[aria-label="Add media"]',
                'button[aria-label="Add an image"]',
                '.share-creation-state__footer-action-item'
            ]

            for selector in media_button_selectors:
                try:
                    await self.page.click(selector, timeout=5000)
                    break
                except:
                    continue

            await human_delay(1, 2)

            # Wait for file input
            file_input = self.page.locator('input[type="file"]')

            # Optimize images for LinkedIn
            optimized_media = []
            for media_path in media_paths:
                if media_path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                    optimized = image_optimizer.optimize_for_platform(
                        media_path,
                        "linkedin"
                    )
                    optimized_media.append(optimized)
                else:
                    optimized_media.append(media_path)

            # Upload files
            await file_input.set_input_files(optimized_media)

            # Wait for upload to complete
            await human_delay(3, 5)

            logger.info(f"Uploaded {len(optimized_media)} media files to LinkedIn")

        except Exception as e:
            logger.error(f"Failed to upload media to LinkedIn: {e}")
            raise

    async def _create_article(
        self,
        text: str,
        title: str = None,
        **kwargs
    ) -> PostResult:
        """Create a LinkedIn article"""
        try:
            # Navigate to article creation
            await self.page.goto("https://www.linkedin.com/pulse/new/", wait_until="networkidle")
            await human_delay(2, 3)

            # Enter title
            if title:
                title_input = self.page.locator('input[placeholder*="Title"]')
                await title_input.fill(title)
                await human_delay(1, 2)

            # Enter content
            content_editor = self.page.locator('.article-editor__content-editor')
            await content_editor.click()
            await human_delay(0.5, 1)

            # Type content
            formatted_text = text_formatter.format_for_platform(text, "linkedin")
            await content_editor.fill(formatted_text)

            await human_delay(2, 3)

            # Click Publish
            await self.page.click('button:has-text("Publish")')

            await human_delay(3, 5)

            logger.info("LinkedIn article created successfully")

            return PostResult(
                success=True,
                platform="linkedin",
                metadata={"type": "article", "title": title}
            )

        except Exception as e:
            logger.error(f"Failed to create LinkedIn article: {e}")
            raise

    async def _create_story(
        self,
        media: List[str],
        text: Optional[str] = None,
        **kwargs
    ) -> PostResult:
        """Create a LinkedIn story"""
        try:
            # Navigate to LinkedIn feed
            await self.page.goto("https://www.linkedin.com/feed/", wait_until="networkidle")
            await human_delay(2, 3)

            # Click on your profile picture or story button
            story_button = self.page.locator('[aria-label="Share a photo"]')
            await story_button.click()

            await human_delay(1, 2)

            # Upload media
            file_input = self.page.locator('input[type="file"]')

            # Optimize first media file for story
            optimized_media = image_optimizer.optimize_for_platform(
                media[0],
                "linkedin",
                target_aspect_ratio=(9, 16)
            )

            await file_input.set_input_files(optimized_media)

            await human_delay(2, 3)

            # Add text if provided
            if text:
                text_input = self.page.locator('textarea[placeholder*="Add text"]')
                await text_input.fill(text)

            await human_delay(1, 2)

            # Click Share
            await self.page.click('button:has-text("Share")')

            await human_delay(3, 4)

            logger.info("LinkedIn story created successfully")

            return PostResult(
                success=True,
                platform="linkedin",
                metadata={"type": "story"}
            )

        except Exception as e:
            logger.error(f"Failed to create LinkedIn story: {e}")
            raise

    async def _get_latest_post_url(self) -> Optional[str]:
        """Get URL of the latest post"""
        try:
            # Wait a bit for post to appear in feed
            await human_delay(2, 3)

            # Refresh page to see new post
            await self.page.reload(wait_until="networkidle")
            await human_delay(2, 3)

            # Find the first post (should be the latest one)
            post_links = self.page.locator('a[href*="/posts/"]')

            if await post_links.count() > 0:
                first_post = post_links.first()
                post_url = await first_post.get_attribute('href')
                return post_url

            return None

        except Exception as e:
            logger.warning(f"Could not get latest post URL: {e}")
            return None

    async def create_company_page_post(
        self,
        company_page_id: str,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        **kwargs
    ) -> PostResult:
        """Create a post on a company page"""
        try:
            # Navigate to company page
            await self.page.goto(
                f"https://www.linkedin.com/company/{company_page_id}/admin/",
                wait_until="networkidle"
            )
            await human_delay(2, 3)

            # Click Create a post
            await self.page.click('button:has-text("Create a post")')
            await human_delay(1, 2)

            # Enter text
            if text:
                formatted_text = text_formatter.format_for_platform(text, "linkedin")

                text_editor = self.page.locator('.share-creation-state__text-editor')
                await text_editor.click()
                await human_delay(0.5, 1)

                await browser_manager.human_type(
                    self.page,
                    '.share-creation-state__text-editor',
                    formatted_text
                )

            await human_delay(1, 2)

            # Upload media if provided
            if media:
                await self._upload_media(media)

            await human_delay(1, 2)

            # Click Post
            await self.page.click('button[aria-label="Post"]')

            await human_delay(3, 5)

            logger.info(f"Company page post created for {company_page_id}")

            return PostResult(
                success=True,
                platform="linkedin",
                metadata={"type": "company_page", "company_id": company_page_id}
            )

        except Exception as e:
            logger.error(f"Failed to create company page post: {e}")
            return PostResult(
                success=False,
                error=str(e),
                platform="linkedin"
            )

    async def send_connection_request(
        self,
        profile_url: str,
        message: Optional[str] = None
    ) -> bool:
        """Send a connection request"""
        try:
            # Navigate to profile
            await self.page.goto(profile_url, wait_until="networkidle")
            await human_delay(2, 3)

            # Click Connect button
            connect_button = self.page.locator('button:has-text("Connect")')
            await connect_button.click()

            await human_delay(1, 2)

            # Add note if message provided
            if message:
                add_note_button = self.page.locator('button:has-text("Add a note")')
                if await add_note_button.is_visible():
                    await add_note_button.click()
                    await human_delay(0.5, 1)

                    message_input = self.page.locator('textarea[name="message"]')
                    await message_input.fill(message[:300])  # LinkedIn limit

            await human_delay(1, 2)

            # Click Send
            await self.page.click('button[aria-label="Send now"]')

            await human_delay(2, 3)

            logger.info(f"Connection request sent to {profile_url}")
            return True

        except Exception as e:
            logger.error(f"Failed to send connection request: {e}")
            return False


# Export
__all__ = ['LinkedInPlatform']
