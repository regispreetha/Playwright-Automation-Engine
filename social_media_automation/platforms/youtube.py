"""
YouTube platform automation
"""
from typing import Optional, List
from pathlib import Path

from platforms import BasePlatform, PostResult
from utils.helpers import human_delay
from content_processor.video_processor import video_processor
from loguru import logger


class YouTubePlatform(BasePlatform):
    """YouTube automation platform"""

    async def create_post(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        video_type: str = "video",  # video, short
        title: str = "Untitled Video",
        **kwargs
    ) -> PostResult:
        """Create a YouTube video upload"""
        try:
            logger.info(f"Creating YouTube {video_type}")

            if not media or not media[0]:
                raise ValueError("Video file is required for YouTube upload")

            if video_type == "video":
                return await self._upload_video(media[0], title, text, **kwargs)
            elif video_type == "short":
                return await self._upload_short(media[0], title, text, **kwargs)
            else:
                raise ValueError(f"Invalid video_type: {video_type}")

        except Exception as e:
            logger.error(f"Failed to create YouTube upload: {e}")
            await self.take_screenshot(f"youtube_error_{video_type}.png")
            return PostResult(
                success=False,
                error=str(e),
                platform="youtube"
            )

    async def _upload_video(
        self,
        video_path: str,
        title: str,
        description: Optional[str] = None,
        **kwargs
    ) -> PostResult:
        """Upload a YouTube video"""
        try:
            # Navigate to YouTube Studio
            await self.page.goto("https://studio.youtube.com", wait_until="networkidle")
            await human_delay(3, 5)

            # Click Create button
            create_button = self.page.locator('#create-icon')
            await create_button.click()
            await human_delay(1, 2)

            # Click Upload videos
            upload_button = self.page.locator('text="Upload videos"')
            await upload_button.click()
            await human_delay(2, 3)

            # Upload video file
            file_input = self.page.locator('input[type="file"]')

            # Optimize video for YouTube
            optimized_video = video_processor.optimize_for_platform(
                video_path,
                "youtube"
            )

            await file_input.set_input_files(optimized_video)
            await human_delay(3, 5)

            # Wait for upload to start
            await self.page.wait_for_selector('#textbox[aria-label*="title"]', timeout=30000)

            # Fill in title
            title_input = self.page.locator('#textbox[aria-label*="title"]')
            await title_input.click()
            await title_input.fill(title[:100])  # YouTube title limit
            await human_delay(1, 2)

            # Fill in description
            if description:
                description_input = self.page.locator('#textbox[aria-label*="description"]')
                await description_input.click()
                await description_input.fill(description[:5000])  # YouTube description limit
                await human_delay(1, 2)

            # Add tags if provided
            if kwargs.get('tags'):
                tags_input = self.page.locator('input[aria-label="Tags"]')
                await tags_input.fill(', '.join(kwargs['tags'][:30]))
                await human_delay(1, 2)

            # Click Next (Details)
            await self.page.click('button:has-text("Next")')
            await human_delay(2, 3)

            # Click Next (Video elements)
            await self.page.click('button:has-text("Next")')
            await human_delay(2, 3)

            # Click Next (Checks)
            await self.page.click('button:has-text("Next")')
            await human_delay(2, 3)

            # Set visibility
            visibility = kwargs.get('visibility', 'public')  # public, unlisted, private
            visibility_radio = self.page.locator(f'#privacy-radios tp-yt-paper-radio-button[name="{visibility.upper()}"]')
            await visibility_radio.click()
            await human_delay(1, 2)

            # Click Publish
            publish_button = self.page.locator('button:has-text("Publish")')
            await publish_button.click()

            # Wait for upload to complete
            await self.page.wait_for_selector('text="Finished processing"', timeout=300000)

            logger.info("YouTube video uploaded successfully")

            return PostResult(
                success=True,
                platform="youtube",
                metadata={"type": "video", "title": title, "visibility": visibility}
            )

        except Exception as e:
            logger.error(f"Failed to upload YouTube video: {e}")
            raise

    async def _upload_short(
        self,
        video_path: str,
        title: str,
        description: Optional[str] = None,
        **kwargs
    ) -> PostResult:
        """Upload a YouTube Short"""
        try:
            # Navigate to YouTube Studio
            await self.page.goto("https://studio.youtube.com", wait_until="networkidle")
            await human_delay(3, 5)

            # Click Create button
            await self.page.click('#create-icon')
            await human_delay(1, 2)

            # Click Upload videos
            await self.page.click('text="Upload videos"')
            await human_delay(2, 3)

            # Upload video
            file_input = self.page.locator('input[type="file"]')

            # Optimize for Shorts (9:16, max 60 seconds)
            optimized_video = video_processor.optimize_for_platform(
                video_path,
                "youtube",
                target_aspect_ratio=(9, 16)
            )

            # Ensure it's under 60 seconds
            video_info = video_processor.get_video_info(optimized_video)
            if video_info['duration'] > 60:
                optimized_video = video_processor.trim_video(
                    optimized_video,
                    start_time=0,
                    duration=60
                )

            await file_input.set_input_files(optimized_video)
            await human_delay(3, 5)

            # Wait for upload
            await self.page.wait_for_selector('#textbox[aria-label*="title"]', timeout=30000)

            # Add "#Shorts" to title for YouTube to recognize it as a Short
            short_title = f"{title} #Shorts"
            title_input = self.page.locator('#textbox[aria-label*="title"]')
            await title_input.fill(short_title[:100])
            await human_delay(1, 2)

            # Fill description
            if description:
                description_input = self.page.locator('#textbox[aria-label*="description"]')
                await description_input.fill(f"{description}\n\n#Shorts")
                await human_delay(1, 2)

            # Continue with publishing steps
            for _ in range(3):
                await self.page.click('button:has-text("Next")')
                await human_delay(2, 3)

            # Set visibility and publish
            visibility = kwargs.get('visibility', 'public')
            await self.page.click(f'#privacy-radios tp-yt-paper-radio-button[name="{visibility.upper()}"]')
            await human_delay(1, 2)

            await self.page.click('button:has-text("Publish")')

            await self.page.wait_for_selector('text="Finished processing"', timeout=300000)

            logger.info("YouTube Short uploaded successfully")

            return PostResult(
                success=True,
                platform="youtube",
                metadata={"type": "short", "title": short_title}
            )

        except Exception as e:
            logger.error(f"Failed to upload YouTube Short: {e}")
            raise


# Export
__all__ = ['YouTubePlatform']
