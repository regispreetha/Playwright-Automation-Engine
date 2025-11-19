"""
Base platform class for social media automation
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, List, Any
from playwright.async_api import Page, BrowserContext
from dataclasses import dataclass
from datetime import datetime

from browser_manager.playwright_wrapper import browser_manager
from auth_manager.session_handler import SessionHandler
from config.platform_configs import platform_configs
from utils.helpers import human_delay, generate_unique_id
from loguru import logger


@dataclass
class PostResult:
    """Result of a social media post"""
    success: bool
    post_id: Optional[str] = None
    post_url: Optional[str] = None
    error: Optional[str] = None
    platform: Optional[str] = None
    timestamp: datetime = None
    metadata: Optional[Dict] = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class BasePlatform(ABC):
    """Base class for all social media platforms"""

    def __init__(self, account_id: str = "default"):
        self.platform_name = self.__class__.__name__.replace("Platform", "").lower()
        self.account_id = account_id
        self.session_handler = SessionHandler(self.platform_name, account_id)
        self.config = platform_configs.get_platform_config(self.platform_name)
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    async def initialize(self, credentials: Optional[Dict] = None) -> bool:
        """Initialize browser context and login if needed"""
        try:
            logger.info(f"Initializing {self.platform_name} platform")

            # Create or get browser context
            self.context = await browser_manager.get_or_create_context(
                platform=self.platform_name,
                account_id=self.account_id
            )

            # Create page
            self.page = await browser_manager.create_page(
                context_id=f"{self.platform_name}_{self.account_id}"
            )

            # Check if session is valid
            await self.page.goto(self.config["base_url"], wait_until="networkidle")
            await human_delay(2, 3)

            is_authenticated = await self.session_handler.validate_session(self.page)

            if not is_authenticated and credentials:
                logger.info(f"Session not valid, attempting login for {self.platform_name}")
                login_success = await self.session_handler.auto_login(
                    self.page,
                    credentials
                )

                if login_success:
                    await self.session_handler.save_session(self.context)
                    logger.info(f"Successfully logged in to {self.platform_name}")
                else:
                    logger.error(f"Failed to login to {self.platform_name}")
                    return False

            logger.info(f"{self.platform_name} platform initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize {self.platform_name}: {e}")
            return False

    @abstractmethod
    async def create_post(
        self,
        text: Optional[str] = None,
        media: Optional[List[str]] = None,
        **kwargs
    ) -> PostResult:
        """Create a post on the platform"""
        pass

    async def cleanup(self, save_session: bool = True):
        """Cleanup resources"""
        try:
            if save_session and self.context:
                await self.session_handler.save_session(self.context)

            if self.page:
                await self.page.close()

            logger.info(f"Cleaned up {self.platform_name} platform resources")

        except Exception as e:
            logger.error(f"Error during cleanup for {self.platform_name}: {e}")

    async def take_screenshot(self, filename: Optional[str] = None) -> str:
        """Take screenshot of current page"""
        if not filename:
            filename = f"{self.platform_name}_{generate_unique_id()}.png"

        return await browser_manager.take_screenshot(self.page, filename)

    async def __aenter__(self):
        """Context manager entry"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.cleanup()
