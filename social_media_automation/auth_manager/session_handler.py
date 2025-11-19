"""
Session management for social media platforms
"""
import json
from typing import Optional, Dict, Any
from pathlib import Path
from datetime import datetime, timedelta
from playwright.async_api import BrowserContext, Page

from config.settings import settings
from utils.helpers import human_delay
from loguru import logger


class SessionHandler:
    """Handle authentication sessions for social media platforms"""

    def __init__(self, platform: str, account_id: str = "default"):
        self.platform = platform.lower()
        self.account_id = account_id
        self.session_id = f"{self.platform}_{self.account_id}"
        self.session_file = settings.SESSION_DIR / f"{self.session_id}_session.json"
        self.metadata_file = settings.SESSION_DIR / f"{self.session_id}_metadata.json"

    async def save_session(self, context: BrowserContext, metadata: Optional[Dict] = None):
        """Save browser session (cookies, localStorage, etc.)"""
        try:
            # Save browser storage state
            storage_state = await context.storage_state()

            with open(self.session_file, 'w') as f:
                json.dump(storage_state, f, indent=2)

            # Save metadata
            session_metadata = {
                "platform": self.platform,
                "account_id": self.account_id,
                "created_at": datetime.now().isoformat(),
                "last_used": datetime.now().isoformat(),
                **(metadata or {})
            }

            with open(self.metadata_file, 'w') as f:
                json.dump(session_metadata, f, indent=2)

            logger.info(f"Session saved for {self.session_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to save session for {self.session_id}: {e}")
            return False

    def load_session(self) -> Optional[Dict]:
        """Load saved browser session"""
        try:
            if not self.session_file.exists():
                logger.warning(f"No session file found for {self.session_id}")
                return None

            with open(self.session_file, 'r') as f:
                storage_state = json.load(f)

            # Update last used timestamp
            self._update_metadata({"last_used": datetime.now().isoformat()})

            logger.info(f"Session loaded for {self.session_id}")
            return storage_state

        except Exception as e:
            logger.error(f"Failed to load session for {self.session_id}: {e}")
            return None

    def get_metadata(self) -> Optional[Dict]:
        """Get session metadata"""
        try:
            if not self.metadata_file.exists():
                return None

            with open(self.metadata_file, 'r') as f:
                return json.load(f)

        except Exception as e:
            logger.error(f"Failed to get metadata for {self.session_id}: {e}")
            return None

    def _update_metadata(self, updates: Dict):
        """Update session metadata"""
        try:
            metadata = self.get_metadata() or {}
            metadata.update(updates)

            with open(self.metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)

        except Exception as e:
            logger.error(f"Failed to update metadata for {self.session_id}: {e}")

    def is_session_valid(self, max_age_days: int = 30) -> bool:
        """Check if session is still valid"""
        try:
            if not self.session_file.exists():
                return False

            metadata = self.get_metadata()
            if not metadata:
                return False

            last_used = datetime.fromisoformat(metadata.get("last_used", ""))
            age = datetime.now() - last_used

            return age.days < max_age_days

        except Exception as e:
            logger.error(f"Failed to validate session for {self.session_id}: {e}")
            return False

    async def validate_session(self, page: Page) -> bool:
        """Validate if session is authenticated by checking page content"""
        try:
            url = page.url

            # Platform-specific validation
            if self.platform == "linkedin":
                return "feed" in url or "mynetwork" in url

            elif self.platform in ["twitter", "x"]:
                return "home" in url or await page.locator('[data-testid="SideNav_AccountSwitcher_Button"]').is_visible()

            elif self.platform == "instagram":
                return await page.locator('svg[aria-label="Home"]').is_visible()

            elif self.platform == "facebook":
                return "Facebook" in await page.title() and await page.locator('[aria-label="Home"]').is_visible()

            elif self.platform == "youtube":
                return await page.locator('ytd-masthead').is_visible()

            elif self.platform == "tiktok":
                return await page.locator('[data-e2e="profile-icon"]').is_visible()

            return False

        except Exception as e:
            logger.error(f"Failed to validate session for {self.platform}: {e}")
            return False

    async def auto_login(
        self,
        page: Page,
        credentials: Dict[str, str],
        headless: bool = True
    ) -> bool:
        """Attempt automatic login for the platform"""
        try:
            logger.info(f"Attempting auto-login for {self.platform}")

            if self.platform == "linkedin":
                return await self._linkedin_login(page, credentials)

            elif self.platform in ["twitter", "x"]:
                return await self._twitter_login(page, credentials)

            elif self.platform == "instagram":
                return await self._instagram_login(page, credentials)

            elif self.platform == "facebook":
                return await self._facebook_login(page, credentials)

            elif self.platform == "youtube":
                return await self._youtube_login(page, credentials)

            elif self.platform == "tiktok":
                return await self._tiktok_login(page, credentials)

            else:
                logger.error(f"Auto-login not implemented for {self.platform}")
                return False

        except Exception as e:
            logger.error(f"Auto-login failed for {self.platform}: {e}")
            return False

    async def _linkedin_login(self, page: Page, credentials: Dict[str, str]) -> bool:
        """Login to LinkedIn"""
        try:
            await page.goto("https://www.linkedin.com/login", wait_until="networkidle")

            # Enter email
            await page.fill('input[name="session_key"]', credentials.get("email", ""))
            await human_delay(0.5, 1.5)

            # Enter password
            await page.fill('input[name="session_password"]', credentials.get("password", ""))
            await human_delay(0.5, 1.5)

            # Click sign in
            await page.click('button[type="submit"]')
            await human_delay(2, 4)

            # Check if logged in
            return await self.validate_session(page)

        except Exception as e:
            logger.error(f"LinkedIn login failed: {e}")
            return False

    async def _twitter_login(self, page: Page, credentials: Dict[str, str]) -> bool:
        """Login to Twitter/X"""
        try:
            await page.goto("https://twitter.com/i/flow/login", wait_until="networkidle")
            await human_delay(2, 3)

            # Enter username/email
            username_input = page.locator('input[autocomplete="username"]')
            await username_input.fill(credentials.get("email", ""))
            await human_delay(0.5, 1.5)

            # Click next
            await page.click('text="Next"')
            await human_delay(2, 3)

            # Enter password
            password_input = page.locator('input[name="password"]')
            await password_input.fill(credentials.get("password", ""))
            await human_delay(0.5, 1.5)

            # Click login
            await page.click('text="Log in"')
            await human_delay(3, 5)

            # Check if logged in
            return await self.validate_session(page)

        except Exception as e:
            logger.error(f"Twitter login failed: {e}")
            return False

    async def _instagram_login(self, page: Page, credentials: Dict[str, str]) -> bool:
        """Login to Instagram"""
        try:
            await page.goto("https://www.instagram.com/accounts/login/", wait_until="networkidle")
            await human_delay(2, 3)

            # Enter username
            await page.fill('input[name="username"]', credentials.get("username", ""))
            await human_delay(0.5, 1.5)

            # Enter password
            await page.fill('input[name="password"]', credentials.get("password", ""))
            await human_delay(0.5, 1.5)

            # Click login
            await page.click('button[type="submit"]')
            await human_delay(3, 5)

            # Handle "Save Your Login Info?" dialog
            try:
                await page.click('text="Not Now"', timeout=5000)
            except:
                pass

            # Handle "Turn on Notifications" dialog
            try:
                await page.click('text="Not Now"', timeout=5000)
            except:
                pass

            await human_delay(1, 2)

            # Check if logged in
            return await self.validate_session(page)

        except Exception as e:
            logger.error(f"Instagram login failed: {e}")
            return False

    async def _facebook_login(self, page: Page, credentials: Dict[str, str]) -> bool:
        """Login to Facebook"""
        try:
            await page.goto("https://www.facebook.com/login", wait_until="networkidle")

            # Enter email
            await page.fill('input[name="email"]', credentials.get("email", ""))
            await human_delay(0.5, 1.5)

            # Enter password
            await page.fill('input[name="pass"]', credentials.get("password", ""))
            await human_delay(0.5, 1.5)

            # Click login
            await page.click('button[name="login"]')
            await human_delay(3, 5)

            # Check if logged in
            return await self.validate_session(page)

        except Exception as e:
            logger.error(f"Facebook login failed: {e}")
            return False

    async def _youtube_login(self, page: Page, credentials: Dict[str, str]) -> bool:
        """Login to YouTube (Google account)"""
        try:
            await page.goto("https://accounts.google.com/signin", wait_until="networkidle")

            # Enter email
            await page.fill('input[type="email"]', credentials.get("email", ""))
            await human_delay(0.5, 1.5)

            # Click next
            await page.click('text="Next"')
            await human_delay(2, 3)

            # Enter password
            await page.fill('input[type="password"]', credentials.get("password", ""))
            await human_delay(0.5, 1.5)

            # Click next
            await page.click('text="Next"')
            await human_delay(3, 5)

            # Navigate to YouTube
            await page.goto("https://www.youtube.com", wait_until="networkidle")

            # Check if logged in
            return await self.validate_session(page)

        except Exception as e:
            logger.error(f"YouTube login failed: {e}")
            return False

    async def _tiktok_login(self, page: Page, credentials: Dict[str, str]) -> bool:
        """Login to TikTok"""
        try:
            await page.goto("https://www.tiktok.com/login", wait_until="networkidle")
            await human_delay(2, 3)

            # Click "Use email" option
            try:
                await page.click('text="Use email"')
                await human_delay(1, 2)
            except:
                pass

            # Enter email
            await page.fill('input[name="email"]', credentials.get("email", ""))
            await human_delay(0.5, 1.5)

            # Enter password
            await page.fill('input[type="password"]', credentials.get("password", ""))
            await human_delay(0.5, 1.5)

            # Click login
            await page.click('button[type="submit"]')
            await human_delay(3, 5)

            # Check if logged in
            return await self.validate_session(page)

        except Exception as e:
            logger.error(f"TikTok login failed: {e}")
            return False

    def delete_session(self):
        """Delete saved session files"""
        try:
            if self.session_file.exists():
                self.session_file.unlink()

            if self.metadata_file.exists():
                self.metadata_file.unlink()

            logger.info(f"Session deleted for {self.session_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete session for {self.session_id}: {e}")
            return False
