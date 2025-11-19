"""
Facebook platform automation
"""
from typing import Optional, List
from pathlib import Path

from platforms import BasePlatform, PostResult
from utils.helpers import human_delay
from content_processor.text_formatter import text_formatter
from content_processor.image_optimizer import image_optimizer
from content_processor.video_processor import video_processor
from loguru import logger


class FacebookPlatform(BasePlatform):
    """Facebook automation platform"""

    async def create_post(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        post_type: str = "personal",  # personal, page, group
        page_id: Optional[str] = None,
        group_id: Optional[str] = None,
        **kwargs
    ) -> PostResult:
        """Create a Facebook post"""
        try:
            logger.info(f"Creating Facebook {post_type} post")

            if post_type == "personal":
                return await self._create_personal_post(text, media, **kwargs)
            elif post_type == "page" and page_id:
                return await self._create_page_post(page_id, text, media, **kwargs)
            elif post_type == "group" and group_id:
                return await self._create_group_post(group_id, text, media, **kwargs)
            else:
                raise ValueError(f"Invalid post_type or missing ID: {post_type}")

        except Exception as e:
            logger.error(f"Failed to create Facebook post: {e}")
            await self.take_screenshot(f"facebook_error_{post_type}.png")
            return PostResult(
                success=False,
                error=str(e),
                platform="facebook"
            )

    async def _create_personal_post(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        **kwargs
    ) -> PostResult:
        """Create a personal Facebook post"""
        try:
            # Navigate to Facebook
            await self.page.goto("https://www.facebook.com/", wait_until="networkidle")
            await human_delay(2, 3)

            # Click on "What's on your mind?" box
            create_post_selectors = [
                '[aria-label="Create a post"]',
                '[placeholder="What\'s on your mind?"]',
                'div[role="button"]>span:has-text("What\'s on your mind?")'
            ]

            clicked = False
            for selector in create_post_selectors:
                try:
                    await self.page.click(selector, timeout=5000)
                    clicked = True
                    break
                except:
                    continue

            if not clicked:
                raise Exception("Could not find create post button")

            await human_delay(1, 2)

            # Wait for composer modal
            await self.page.wait_for_selector('[role="dialog"]', timeout=10000)

            # Add text
            if text:
                formatted_text = text_formatter.format_for_platform(text, "facebook")

                # Find text area in modal
                text_area = self.page.locator('[role="dialog"] div[contenteditable="true"]').first()
                await text_area.click()
                await human_delay(0.5, 1)

                await text_area.fill(formatted_text)
                await human_delay(1, 2)

            # Upload media if provided
            if media:
                await self._upload_media(media)

            await human_delay(1, 2)

            # Click Post button
            post_button = self.page.locator('[role="dialog"] div[aria-label="Post"]')
            await post_button.click()

            await human_delay(3, 5)

            logger.info("Facebook personal post created successfully")

            return PostResult(
                success=True,
                platform="facebook",
                metadata={"type": "personal", "has_media": bool(media)}
            )

        except Exception as e:
            logger.error(f"Failed to create Facebook personal post: {e}")
            raise

    async def _upload_media(self, media_paths: List[str]):
        """Upload media to Facebook post"""
        try:
            # Click photo/video button
            photo_button = self.page.locator('[aria-label="Photo/video"]')
            await photo_button.click()
            await human_delay(1, 2)

            # Find file input
            file_input = self.page.locator('input[type="file"]')

            # Optimize media for Facebook
            optimized_media = []
            for media_path in media_paths:
                if media_path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                    optimized = image_optimizer.optimize_for_platform(
                        media_path,
                        "facebook"
                    )
                    optimized_media.append(optimized)
                else:
                    optimized_media.append(media_path)

            # Upload files
            await file_input.set_input_files(optimized_media)

            # Wait for upload
            await human_delay(3, 5)

            logger.info(f"Uploaded {len(optimized_media)} media files to Facebook")

        except Exception as e:
            logger.error(f"Failed to upload media to Facebook: {e}")
            raise

    async def _create_page_post(
        self,
        page_id: str,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        **kwargs
    ) -> PostResult:
        """Create a Facebook page post"""
        try:
            # Navigate to page
            await self.page.goto(f"https://www.facebook.com/{page_id}", wait_until="networkidle")
            await human_delay(2, 3)

            # Click create post
            await self.page.click('[role="button"]:has-text("Write something")')
            await human_delay(1, 2)

            # Add text
            if text:
                formatted_text = text_formatter.format_for_platform(text, "facebook")

                text_area = self.page.locator('[role="dialog"] div[contenteditable="true"]').first()
                await text_area.fill(formatted_text)
                await human_delay(1, 2)

            # Upload media if provided
            if media:
                await self._upload_media(media)

            await human_delay(1, 2)

            # Click Post
            await self.page.click('[role="dialog"] div[aria-label="Post"]')

            await human_delay(3, 5)

            logger.info(f"Facebook page post created for {page_id}")

            return PostResult(
                success=True,
                platform="facebook",
                metadata={"type": "page", "page_id": page_id}
            )

        except Exception as e:
            logger.error(f"Failed to create Facebook page post: {e}")
            raise

    async def _create_group_post(
        self,
        group_id: str,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        **kwargs
    ) -> PostResult:
        """Create a Facebook group post"""
        try:
            # Navigate to group
            await self.page.goto(f"https://www.facebook.com/groups/{group_id}", wait_until="networkidle")
            await human_delay(2, 3)

            # Click create post in group
            await self.page.click('[aria-label="Create a public post"]')
            await human_delay(1, 2)

            # Add text
            if text:
                formatted_text = text_formatter.format_for_platform(text, "facebook")

                text_area = self.page.locator('[role="dialog"] div[contenteditable="true"]').first()
                await text_area.fill(formatted_text)
                await human_delay(1, 2)

            # Upload media if provided
            if media:
                await self._upload_media(media)

            await human_delay(1, 2)

            # Click Post
            await self.page.click('[role="dialog"] div[aria-label="Post"]')

            await human_delay(3, 5)

            logger.info(f"Facebook group post created for {group_id}")

            return PostResult(
                success=True,
                platform="facebook",
                metadata={"type": "group", "group_id": group_id}
            )

        except Exception as e:
            logger.error(f"Failed to create Facebook group post: {e}")
            raise


# Export
__all__ = ['FacebookPlatform']
