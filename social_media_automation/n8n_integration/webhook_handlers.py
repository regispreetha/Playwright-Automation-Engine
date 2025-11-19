"""
Webhook handlers for n8n integration
"""
import aiohttp
from typing import Dict, Any, Optional
from datetime import datetime

from platforms import PostResult
from config.settings import settings
from loguru import logger


class WebhookHandler:
    """Handle webhook callbacks to n8n"""

    async def send_webhook(
        self,
        webhook_url: str,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None
    ) -> bool:
        """Send webhook POST request"""
        try:
            default_headers = {
                "Content-Type": "application/json",
                "User-Agent": f"{settings.APP_NAME}/{settings.APP_VERSION}"
            }

            if settings.N8N_API_KEY:
                default_headers["Authorization"] = f"Bearer {settings.N8N_API_KEY}"

            if headers:
                default_headers.update(headers)

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    webhook_url,
                    json=data,
                    headers=default_headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status >= 400:
                        logger.error(
                            f"Webhook failed with status {response.status}: {await response.text()}"
                        )
                        return False

                    logger.info(f"Webhook sent successfully to {webhook_url}")
                    return True

        except Exception as e:
            logger.error(f"Failed to send webhook: {e}")
            return False

    async def send_status_update(
        self,
        webhook_url: str,
        job_id: str,
        status: str,
        platform: str,
        metadata: Optional[Dict] = None
    ) -> bool:
        """Send status update webhook"""
        data = {
            "event": "status_update",
            "job_id": job_id,
            "platform": platform,
            "status": status,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }

        return await self.send_webhook(webhook_url, data)

    async def send_post_result(
        self,
        webhook_url: str,
        job_id: str,
        result: PostResult
    ) -> bool:
        """Send post result webhook"""
        data = {
            "event": "post_completed",
            "job_id": job_id,
            "success": result.success,
            "platform": result.platform,
            "post_id": result.post_id,
            "post_url": result.post_url,
            "timestamp": result.timestamp.isoformat() if result.timestamp else None,
            "metadata": result.metadata,
            "error": result.error
        }

        return await self.send_webhook(webhook_url, data)

    async def send_error(
        self,
        webhook_url: str,
        job_id: str,
        error: str,
        platform: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> bool:
        """Send error webhook"""
        data = {
            "event": "error",
            "job_id": job_id,
            "platform": platform,
            "error": error,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }

        return await self.send_webhook(webhook_url, data)

    async def send_analytics_update(
        self,
        webhook_url: str,
        post_id: str,
        analytics: Dict[str, Any]
    ) -> bool:
        """Send analytics update webhook"""
        data = {
            "event": "analytics_update",
            "post_id": post_id,
            "analytics": analytics,
            "timestamp": datetime.now().isoformat()
        }

        return await self.send_webhook(webhook_url, data)
