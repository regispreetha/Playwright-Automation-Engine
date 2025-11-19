"""
Instagram platform automation
"""
from typing import Optional, List
from pathlib import Path

from platforms import BasePlatform, PostResult
from utils.helpers import human_delay
from content_processor.text_formatter import text_formatter
from content_processor.image_optimizer import image_optimizer
from content_processor.video_processor import video_processor
from loguru import logger


class InstagramPlatform(BasePlatform):
    """Instagram automation platform"""

    async def create_post(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        post_type: str = "feed",  # feed, story, reel
        **kwargs
    ) -> PostResult:
        """Create an Instagram post"""
        try:
            logger.info(f"Creating Instagram {post_type} post")

            if post_type == "feed":
                return await self._create_feed_post(text, media, **kwargs)
            elif post_type == "story":
                return await self._create_story(media, text, **kwargs)
            elif post_type == "reel":
                return await self._create_reel(media[0], text, **kwargs)
            else:
                raise ValueError(f"Invalid post_type: {post_type}")

        except Exception as e:
            logger.error(f"Failed to create Instagram post: {e}")
            await self.take_screenshot(f"instagram_error_{post_type}.png")
            return PostResult(
                success=False,
                error=str(e),
                platform="instagram"
            )

    async def _create_feed_post(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        **kwargs
    ) -> PostResult:
        """Create an Instagram feed post"""
        try:
            # Navigate to Instagram
            await self.page.goto("https://www.instagram.com/", wait_until="networkidle")
            await human_delay(2, 3)

            # Click Create/New Post button
            create_button_selectors = [
                'svg[aria-label="New post"]',
                'a[href="#"]>svg[aria-label="New post"]',
                '[aria-label="New post"]'
            ]

            clicked = False
            for selector in create_button_selectors:
                try:
                    await self.page.click(selector, timeout=5000)
                    clicked = True
                    break
                except:
                    continue

            if not clicked:
                raise Exception("Could not find Create/New Post button")

            await human_delay(1, 2)

            # Upload media
            if media:
                file_input = self.page.locator('input[type="file"]').first()

                # Optimize media for Instagram
                optimized_media = []
                for media_path in media[:10]:  # Instagram allows up to 10 images
                    if media_path.lower().endswith(('.jpg', '.jpeg', '.png')):
                        optimized = image_optimizer.optimize_for_platform(
                            media_path,
                            "instagram",
                            target_aspect_ratio=(1, 1)  # Square by default
                        )
                        optimized_media.append(optimized)
                    else:
                        optimized_media.append(media_path)

                await file_input.set_input_files(optimized_media)
                await human_delay(2, 3)

            # Click Next
            next_button = self.page.locator('button:has-text("Next")')
            await next_button.click()
            await human_delay(2, 3)

            # Click Next again (filters/editing screen)
            await next_button.click()
            await human_delay(2, 3)

            # Add caption
            if text:
                formatted_text = text_formatter.format_for_platform(text, "instagram")

                caption_area = self.page.locator('textarea[aria-label="Write a caption..."]')
                await caption_area.fill(formatted_text)
                await human_delay(1, 2)

            # Add location if provided
            if kwargs.get('location'):
                location_input = self.page.locator('input[placeholder="Add location"]')
                await location_input.fill(kwargs['location'])
                await human_delay(1, 2)

                # Select first location suggestion
                await self.page.click('button[role="button"]')
                await human_delay(1, 2)

            # Click Share
            share_button = self.page.locator('button:has-text("Share")')
            await share_button.click()

            await human_delay(3, 5)

            # Wait for post to be shared
            await self.page.wait_for_selector('text="Your post has been shared"', timeout=10000)

            logger.info("Instagram feed post created successfully")

            return PostResult(
                success=True,
                platform="instagram",
                metadata={"type": "feed", "media_count": len(media) if media else 0}
            )

        except Exception as e:
            logger.error(f"Failed to create Instagram feed post: {e}")
            raise

    async def _create_story(
        self,
        media: List[str],
        text: Optional[str] = None,
        **kwargs
    ) -> PostResult:
        """Create an Instagram story"""
        try:
            # Navigate to Instagram
            await self.page.goto("https://www.instagram.com/", wait_until="networkidle")
            await human_delay(2, 3)

            # Click on your story button
            your_story = self.page.locator('button:has-text("Your story")')
            await your_story.click()
            await human_delay(1, 2)

            # Upload media
            file_input = self.page.locator('input[type="file"]')

            # Optimize for story (9:16 aspect ratio)
            optimized_media = image_optimizer.optimize_for_platform(
                media[0],
                "instagram",
                target_aspect_ratio=(9, 16)
            )

            await file_input.set_input_files(optimized_media)
            await human_delay(3, 4)

            # Add text if provided
            if text:
                # Click text tool
                text_tool = self.page.locator('[aria-label="Text"]')
                await text_tool.click()
                await human_delay(0.5, 1)

                # Type text
                text_input = self.page.locator('textarea')
                await text_input.fill(text)
                await human_delay(1, 2)

                # Click Done
                await self.page.click('button:has-text("Done")')

            await human_delay(1, 2)

            # Click Share to story
            share_button = self.page.locator('button:has-text("Share")')
            await share_button.click()

            await human_delay(3, 4)

            logger.info("Instagram story created successfully")

            return PostResult(
                success=True,
                platform="instagram",
                metadata={"type": "story"}
            )

        except Exception as e:
            logger.error(f"Failed to create Instagram story: {e}")
            raise

    async def _create_reel(
        self,
        video_path: str,
        caption: Optional[str] = None,
        **kwargs
    ) -> PostResult:
        """Create an Instagram reel"""
        try:
            # Navigate to Instagram
            await self.page.goto("https://www.instagram.com/", wait_until="networkidle")
            await human_delay(2, 3)

            # Click Create button
            await self.page.click('svg[aria-label="New post"]')
            await human_delay(1, 2)

            # Upload video
            file_input = self.page.locator('input[type="file"]')

            # Optimize video for reel
            optimized_video = video_processor.optimize_for_platform(
                video_path,
                "instagram",
                target_aspect_ratio=(9, 16)
            )

            await file_input.set_input_files(optimized_video)
            await human_delay(3, 5)

            # Wait for video to upload
            await self.page.wait_for_selector('button:has-text("Next")', timeout=30000)

            # Click Next
            await self.page.click('button:has-text("Next")')
            await human_delay(2, 3)

            # Click Next again
            await self.page.click('button:has-text("Next")')
            await human_delay(2, 3)

            # Add caption
            if caption:
                formatted_caption = text_formatter.format_for_platform(caption, "instagram")

                caption_area = self.page.locator('textarea[aria-label="Write a caption..."]')
                await caption_area.fill(formatted_caption)
                await human_delay(1, 2)

            # Share
            await self.page.click('button:has-text("Share")')

            await human_delay(5, 7)

            logger.info("Instagram reel created successfully")

            return PostResult(
                success=True,
                platform="instagram",
                metadata={"type": "reel"}
            )

        except Exception as e:
            logger.error(f"Failed to create Instagram reel: {e}")
            raise


# Export
__all__ = ['InstagramPlatform']
