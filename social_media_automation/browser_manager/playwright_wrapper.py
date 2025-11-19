"""
Playwright wrapper for browser automation with advanced features
"""
import asyncio
import random
from typing import Optional, Dict, Any, List
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright
from pathlib import Path
import json

from config.settings import settings
from browser_manager.stealth_config import StealthConfig
from utils.helpers import get_random_user_agent, human_delay


class PlaywrightWrapper:
    """Wrapper class for Playwright browser automation"""

    def __init__(self):
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.contexts: Dict[str, BrowserContext] = {}
        self.pages: Dict[str, Page] = {}
        self.stealth_config = StealthConfig()

    async def initialize(self):
        """Initialize Playwright and launch browser"""
        if not self.playwright:
            self.playwright = await async_playwright().start()

        if not self.browser:
            browser_type = getattr(self.playwright, settings.BROWSER_TYPE)

            launch_args = {
                "headless": settings.HEADLESS,
                "slow_mo": settings.SLOW_MO if settings.DEBUG else 0,
            }

            # Add proxy settings if enabled
            if settings.PROXY_ENABLED and settings.PROXY_SERVER:
                launch_args["proxy"] = {
                    "server": settings.PROXY_SERVER,
                    "username": settings.PROXY_USERNAME,
                    "password": settings.PROXY_PASSWORD,
                }

            # Additional chromium arguments for stealth
            if settings.BROWSER_TYPE == "chromium":
                launch_args["args"] = [
                    "--disable-blink-features=AutomationControlled",
                    "--disable-features=IsolateOrigins,site-per-process",
                    "--disable-site-isolation-trials",
                    "--disable-web-security",
                    "--disable-features=VizDisplayCompositor",
                    "--disable-background-networking",
                    "--disable-background-timer-throttling",
                    "--disable-backgrounding-occluded-windows",
                    "--disable-breakpad",
                    "--disable-component-extensions-with-background-pages",
                    "--disable-dev-shm-usage",
                    "--disable-extensions",
                    "--disable-features=TranslateUI",
                    "--disable-ipc-flooding-protection",
                    "--disable-renderer-backgrounding",
                    "--enable-features=NetworkService,NetworkServiceInProcess",
                    "--force-color-profile=srgb",
                    "--hide-scrollbars",
                    "--metrics-recording-only",
                    "--mute-audio",
                    "--no-default-browser-check",
                    "--no-first-run",
                    "--no-sandbox",
                ]

            self.browser = await browser_type.launch(**launch_args)

    async def create_context(
        self,
        context_id: str,
        user_agent: Optional[str] = None,
        viewport: Optional[Dict[str, int]] = None,
        locale: str = "en-US",
        timezone: str = "America/New_York",
        geolocation: Optional[Dict[str, float]] = None,
        permissions: Optional[List[str]] = None,
        storage_state: Optional[str] = None,
    ) -> BrowserContext:
        """Create a new browser context with optional stealth settings"""

        if not self.browser:
            await self.initialize()

        # Use random user agent if not provided and setting is enabled
        if not user_agent and settings.RANDOM_USER_AGENT:
            user_agent = get_random_user_agent()

        # Default viewport
        if not viewport:
            viewport = {
                "width": random.randint(1280, 1920),
                "height": random.randint(720, 1080),
            }

        context_options = {
            "viewport": viewport,
            "user_agent": user_agent,
            "locale": locale,
            "timezone_id": timezone,
            "permissions": permissions or [],
            "accept_downloads": True,
            "ignore_https_errors": True,
        }

        if geolocation:
            context_options["geolocation"] = geolocation

        # Load storage state if provided (for session persistence)
        if storage_state and Path(storage_state).exists():
            context_options["storage_state"] = storage_state

        context = await self.browser.new_context(**context_options)

        # Apply stealth scripts if enabled
        if settings.STEALTH_MODE:
            await self._apply_stealth_scripts(context)

        self.contexts[context_id] = context
        return context

    async def _apply_stealth_scripts(self, context: BrowserContext):
        """Apply stealth scripts to context to avoid detection"""

        # Add initialization script to all pages in this context
        await context.add_init_script(self.stealth_config.get_stealth_script())

    async def create_page(
        self,
        context_id: str,
        page_id: Optional[str] = None,
    ) -> Page:
        """Create a new page in the specified context"""

        if context_id not in self.contexts:
            raise ValueError(f"Context {context_id} not found")

        page = await self.contexts[context_id].new_page()

        # Set default timeout
        page.set_default_timeout(settings.BROWSER_TIMEOUT)

        # Store page reference
        if page_id:
            self.pages[page_id] = page
        else:
            self.pages[f"{context_id}_page"] = page

        return page

    async def get_or_create_context(
        self,
        platform: str,
        account_id: str = "default",
        **kwargs
    ) -> BrowserContext:
        """Get existing context or create new one for platform/account"""

        context_id = f"{platform}_{account_id}"

        if context_id in self.contexts:
            return self.contexts[context_id]

        # Load session if exists
        session_file = settings.SESSION_DIR / f"{context_id}_session.json"

        return await self.create_context(
            context_id=context_id,
            storage_state=str(session_file) if session_file.exists() else None,
            **kwargs
        )

    async def save_context_state(self, context_id: str):
        """Save context state (cookies, localStorage, etc.) for session persistence"""

        if context_id not in self.contexts:
            return

        context = self.contexts[context_id]
        session_file = settings.SESSION_DIR / f"{context_id}_session.json"

        storage_state = await context.storage_state()

        with open(session_file, "w") as f:
            json.dump(storage_state, f, indent=2)

    async def human_type(
        self,
        page: Page,
        selector: str,
        text: str,
        delay_range: tuple = (50, 150)
    ):
        """Type text with human-like delays between keystrokes"""

        await page.click(selector)
        await page.fill(selector, "")  # Clear existing text

        for char in text:
            await page.type(selector, char, delay=random.randint(*delay_range))

    async def human_scroll(
        self,
        page: Page,
        direction: str = "down",
        distance: int = None,
        duration: float = 1.0
    ):
        """Scroll page with human-like behavior"""

        if distance is None:
            distance = random.randint(300, 800)

        steps = int(duration * 10)  # 10 steps per second
        step_distance = distance / steps

        for _ in range(steps):
            scroll_delta = step_distance if direction == "down" else -step_distance

            await page.evaluate(f"window.scrollBy(0, {scroll_delta})")
            await asyncio.sleep(0.1)

    async def random_mouse_movement(self, page: Page):
        """Perform random mouse movements to appear more human"""

        viewport_size = page.viewport_size

        for _ in range(random.randint(2, 5)):
            x = random.randint(0, viewport_size["width"])
            y = random.randint(0, viewport_size["height"])

            await page.mouse.move(x, y)
            await human_delay(0.2, 0.5)

    async def take_screenshot(
        self,
        page: Page,
        filename: str,
        full_page: bool = False
    ) -> str:
        """Take screenshot and save to storage"""

        screenshot_path = settings.LOG_DIR / "screenshots" / filename

        screenshot_path.parent.mkdir(parents=True, exist_ok=True)

        await page.screenshot(path=str(screenshot_path), full_page=full_page)

        return str(screenshot_path)

    async def close_context(self, context_id: str, save_state: bool = True):
        """Close browser context and optionally save state"""

        if context_id in self.contexts:
            if save_state:
                await self.save_context_state(context_id)

            await self.contexts[context_id].close()
            del self.contexts[context_id]

            # Remove associated pages
            pages_to_remove = [
                page_id for page_id in self.pages
                if page_id.startswith(context_id)
            ]
            for page_id in pages_to_remove:
                del self.pages[page_id]

    async def close_all(self):
        """Close all contexts and browser"""

        for context_id in list(self.contexts.keys()):
            await self.close_context(context_id)

        if self.browser:
            await self.browser.close()
            self.browser = None

        if self.playwright:
            await self.playwright.stop()
            self.playwright = None

    async def __aenter__(self):
        """Context manager entry"""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.close_all()


# Singleton instance
browser_manager = PlaywrightWrapper()
