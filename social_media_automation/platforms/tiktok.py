"""
TikTok platform automation
"""
from typing import Optional, List
from pathlib import Path

from platforms import BasePlatform, PostResult
from utils.helpers import human_delay
from content_processor.text_formatter import text_formatter
from content_processor.video_processor import video_processor
from loguru import logger


class TikTokPlatform(BasePlatform):
    """TikTok automation platform"""

    async def create_post(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        **kwargs
    ) -> PostResult:
        """Create a TikTok video post"""
        try:
            logger.info("Creating TikTok post")

            if not media or not media[0]:
                raise ValueError("Video file is required for TikTok post")

            return await self._create_tiktok_post(media[0], text, **kwargs)

        except Exception as e:
            logger.error(f"Failed to create TikTok post: {e}")
            await self.take_screenshot("tiktok_error.png")
            return PostResult(
                success=False,
                error=str(e),
                platform="tiktok"
            )

    async def _create_tiktok_post(
        self,
        video_path: str,
        caption: Optional[str] = None,
        **kwargs
    ) -> PostResult:
        """Create a TikTok video post"""
        try:
            # Navigate to TikTok
            await self.page.goto("https://www.tiktok.com/", wait_until="networkidle")
            await human_delay(2, 3)

            # Click Upload button
            upload_button_selectors = [
                'a[href="/upload"]',
                'button:has-text("Upload")',
                'svg[data-e2e="upload-icon"]'
            ]

            clicked = False
            for selector in upload_button_selectors:
                try:
                    await self.page.click(selector, timeout=5000)
                    clicked = True
                    break
                except:
                    continue

            if not clicked:
                raise Exception("Could not find Upload button")

            await human_delay(2, 3)

            # Upload video file
            file_input = self.page.locator('input[type="file"]')

            # Optimize video for TikTok (9:16 aspect ratio)
            optimized_video = video_processor.optimize_for_platform(
                video_path,
                "tiktok",
                target_aspect_ratio=(9, 16)
            )

            await file_input.set_input_files(optimized_video)

            # Wait for upload to complete
            await human_delay(10, 15)

            # Wait for caption input to appear
            await self.page.wait_for_selector('div[contenteditable="true"]', timeout=30000)

            # Add caption
            if caption:
                formatted_caption = text_formatter.format_for_platform(caption, "tiktok")

                caption_input = self.page.locator('div[contenteditable="true"]').first()
                await caption_input.click()
                await human_delay(0.5, 1)

                await caption_input.fill(formatted_caption)
                await human_delay(1, 2)

            # Set cover if needed
            if kwargs.get('cover_time'):
                # TikTok allows selecting a frame as cover
                # This would require more complex interaction
                pass

            # Set privacy settings
            privacy = kwargs.get('privacy', 'public')  # public, friends, private

            if privacy == 'friends':
                friends_radio = self.page.locator('input[value="1"]')  # Friends
                await friends_radio.click()
            elif privacy == 'private':
                private_radio = self.page.locator('input[value="2"]')  # Private
                await private_radio.click()

            await human_delay(1, 2)

            # Allow comments, duet, stitch based on kwargs
            if not kwargs.get('allow_comments', True):
                comments_toggle = self.page.locator('div:has-text("Allow comments") input')
                await comments_toggle.click()

            if not kwargs.get('allow_duet', True):
                duet_toggle = self.page.locator('div:has-text("Allow Duet") input')
                await duet_toggle.click()

            if not kwargs.get('allow_stitch', True):
                stitch_toggle = self.page.locator('div:has-text("Allow Stitch") input')
                await stitch_toggle.click()

            await human_delay(1, 2)

            # Click Post button
            post_button_selectors = [
                'button:has-text("Post")',
                'button[data-e2e="post-button"]'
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

            # Wait for post to be uploaded
            await human_delay(5, 10)

            # Wait for success message or redirect
            try:
                await self.page.wait_for_selector('text="Your video is being uploaded"', timeout=10000)
            except:
                pass

            logger.info("TikTok post created successfully")

            return PostResult(
                success=True,
                platform="tiktok",
                metadata={"privacy": privacy}
            )

        except Exception as e:
            logger.error(f"Failed to create TikTok post: {e}")
            raise


# Export
__all__ = ['TikTokPlatform']
