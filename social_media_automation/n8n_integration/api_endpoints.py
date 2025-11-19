"""
n8n Integration API Endpoints
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
import asyncio

from platforms.linkedin import LinkedInPlatform
from platforms.twitter import TwitterPlatform
from platforms.instagram import InstagramPlatform
from platforms.facebook import FacebookPlatform
from platforms.youtube import YouTubePlatform
from platforms.tiktok import TikTokPlatform
from n8n_integration.webhook_handlers import WebhookHandler
from analytics.performance_tracker import performance_tracker
from content_processor.text_formatter import text_formatter
from content_processor.hashtag_engine import hashtag_engine
from content_processor.image_optimizer import image_optimizer
from content_processor.video_processor import video_processor
from config.settings import settings
from utils.helpers import generate_unique_id
from loguru import logger

router = APIRouter()
webhook_handler = WebhookHandler()


# Request Models
class SinglePostRequest(BaseModel):
    platform: str = Field(..., description="Platform: linkedin, twitter, instagram, facebook, youtube, tiktok")
    text: Optional[str] = Field(None, description="Post text content")
    media: Optional[List[str]] = Field(None, description="List of media file paths or URLs")
    account_id: str = Field("default", description="Account identifier for multi-account support")
    post_type: Optional[str] = Field("feed", description="Post type (feed, story, reel, etc.)")
    credentials: Optional[Dict[str, str]] = Field(None, description="Platform credentials")
    metadata: Optional[Dict[str, Any]] = Field({}, description="Additional metadata")
    callback_url: Optional[str] = Field(None, description="Webhook callback URL for status updates")


class MultiPostRequest(BaseModel):
    platforms: List[str] = Field(..., description="List of platforms")
    text: Optional[str] = None
    media: Optional[List[str]] = None
    account_id: str = "default"
    optimize_per_platform: bool = True
    credentials: Optional[Dict[str, Dict[str, str]]] = None
    metadata: Optional[Dict[str, Any]] = {}
    callback_url: Optional[str] = None


class SchedulePostRequest(BaseModel):
    platform: str
    text: Optional[str] = None
    media: Optional[List[str]] = None
    account_id: str = "default"
    scheduled_time: datetime
    timezone: str = "America/New_York"
    credentials: Optional[Dict[str, str]] = None
    metadata: Optional[Dict[str, Any]] = {}
    callback_url: Optional[str] = None


class ContentOptimizeRequest(BaseModel):
    text: Optional[str] = None
    media: Optional[List[str]] = None
    platform: str
    optimize_hashtags: bool = True
    optimize_text: bool = True
    optimize_media: bool = True
    generate_suggestions: bool = True


# Platform factory
def get_platform_instance(platform: str, account_id: str = "default"):
    """Get platform instance based on platform name"""
    platform_map = {
        "linkedin": LinkedInPlatform,
        "twitter": TwitterPlatform,
        "x": TwitterPlatform,
        "instagram": InstagramPlatform,
        "facebook": FacebookPlatform,
        "youtube": YouTubePlatform,
        "tiktok": TikTokPlatform,
    }

    platform_class = platform_map.get(platform.lower())
    if not platform_class:
        raise ValueError(f"Unsupported platform: {platform}")

    return platform_class(account_id=account_id)


# Endpoints
@router.post("/post/single")
async def create_single_post(request: SinglePostRequest, background_tasks: BackgroundTasks):
    """
    Create a post on a single platform

    This endpoint allows you to post content to a single social media platform.
    Supports text, images, and videos with platform-specific optimization.
    """
    try:
        job_id = generate_unique_id("job")
        logger.info(f"Creating single post on {request.platform} - Job ID: {job_id}")

        # Add job to background tasks
        background_tasks.add_task(
            execute_single_post,
            request,
            job_id
        )

        return JSONResponse({
            "success": True,
            "job_id": job_id,
            "platform": request.platform,
            "status": "queued",
            "message": f"Post queued for {request.platform}"
        })

    except Exception as e:
        logger.error(f"Failed to queue single post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def execute_single_post(request: SinglePostRequest, job_id: str):
    """Execute single post in background"""
    try:
        # Update status to processing
        if request.callback_url:
            await webhook_handler.send_status_update(
                request.callback_url,
                job_id=job_id,
                status="processing",
                platform=request.platform
            )

        # Get platform instance
        platform = get_platform_instance(request.platform, request.account_id)

        # Initialize platform with credentials
        credentials = request.credentials or {
            "email": getattr(settings, f"{request.platform.upper()}_EMAIL"),
            "password": getattr(settings, f"{request.platform.upper()}_PASSWORD"),
            "username": getattr(settings, f"{request.platform.upper()}_USERNAME", None),
        }

        init_success = await platform.initialize(credentials)

        if not init_success:
            raise Exception(f"Failed to initialize {request.platform}")

        # Create post
        result = await platform.create_post(
            text=request.text,
            media=request.media,
            post_type=request.post_type,
            **request.metadata
        )

        # Cleanup
        await platform.cleanup()

        # Track analytics
        if result.success:
            await performance_tracker.track_post(
                platform=request.platform,
                post_id=result.post_id,
                post_url=result.post_url,
                content_type=request.post_type,
                metadata=result.metadata
            )

        # Send success callback
        if request.callback_url:
            await webhook_handler.send_post_result(
                request.callback_url,
                job_id=job_id,
                result=result
            )

        logger.info(f"Single post completed - Job ID: {job_id}, Success: {result.success}")

    except Exception as e:
        logger.error(f"Failed to execute single post: {e}")

        # Send error callback
        if request.callback_url:
            await webhook_handler.send_error(
                request.callback_url,
                job_id=job_id,
                error=str(e),
                platform=request.platform
            )


@router.post("/post/multi")
async def create_multi_post(request: MultiPostRequest, background_tasks: BackgroundTasks):
    """
    Create posts across multiple platforms simultaneously

    Cross-platform posting with automatic content optimization for each platform.
    """
    try:
        job_id = generate_unique_id("multi")
        logger.info(f"Creating multi-platform post - Job ID: {job_id}")

        # Add job to background tasks
        background_tasks.add_task(
            execute_multi_post,
            request,
            job_id
        )

        return JSONResponse({
            "success": True,
            "job_id": job_id,
            "platforms": request.platforms,
            "status": "queued",
            "message": f"Multi-platform post queued for {len(request.platforms)} platforms"
        })

    except Exception as e:
        logger.error(f"Failed to queue multi post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def execute_multi_post(request: MultiPostRequest, job_id: str):
    """Execute multi-platform post in background"""
    try:
        results = {}

        # Create tasks for each platform
        tasks = []
        for platform in request.platforms:
            # Optimize content for platform if enabled
            text = request.text
            if request.optimize_per_platform and text:
                text = text_formatter.format_for_platform(text, platform)

            # Create single post request for each platform
            single_request = SinglePostRequest(
                platform=platform,
                text=text,
                media=request.media,
                account_id=request.account_id,
                credentials=request.credentials.get(platform) if request.credentials else None,
                metadata=request.metadata,
                callback_url=request.callback_url
            )

            # Execute post
            task = execute_single_post(single_request, f"{job_id}_{platform}")
            tasks.append(task)

        # Execute all posts concurrently
        await asyncio.gather(*tasks, return_exceptions=True)

        logger.info(f"Multi-platform post completed - Job ID: {job_id}")

    except Exception as e:
        logger.error(f"Failed to execute multi post: {e}")


@router.post("/schedule")
async def schedule_post(request: SchedulePostRequest):
    """
    Schedule a post for later publishing

    Schedule content to be posted at a specific time with automated posting.
    """
    try:
        job_id = generate_unique_id("sched")
        logger.info(f"Scheduling post for {request.platform} at {request.scheduled_time}")

        # In production, use APScheduler or Celery for scheduling
        # For now, store in database and use background task

        return JSONResponse({
            "success": True,
            "job_id": job_id,
            "platform": request.platform,
            "scheduled_time": request.scheduled_time.isoformat(),
            "status": "scheduled",
            "message": f"Post scheduled for {request.scheduled_time}"
        })

    except Exception as e:
        logger.error(f"Failed to schedule post: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/{post_id}")
async def get_post_analytics(post_id: str):
    """
    Get analytics for a specific post

    Retrieve engagement metrics, reach, and performance data for a post.
    """
    try:
        analytics = await performance_tracker.get_post_analytics(post_id)

        if not analytics:
            raise HTTPException(status_code=404, detail="Post not found")

        return JSONResponse({
            "success": True,
            "post_id": post_id,
            "analytics": analytics
        })

    except Exception as e:
        logger.error(f"Failed to get post analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/content/optimize")
async def optimize_content(request: ContentOptimizeRequest):
    """
    Optimize content for a specific platform

    Automatically format text, optimize media, and generate hashtag suggestions.
    """
    try:
        optimized = {
            "original": {
                "text": request.text,
                "media": request.media
            },
            "optimized": {},
            "suggestions": {}
        }

        # Optimize text
        if request.optimize_text and request.text:
            optimized["optimized"]["text"] = text_formatter.format_for_platform(
                request.text,
                request.platform
            )

        # Optimize hashtags
        if request.optimize_hashtags and request.text:
            hashtags = hashtag_engine.generate_hashtags(
                request.text,
                platform=request.platform,
                count=10
            )
            optimized["suggestions"]["hashtags"] = hashtags

        # Optimize media
        if request.optimize_media and request.media:
            optimized_media = []
            for media_path in request.media:
                if media_path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                    optimized_path = image_optimizer.optimize_for_platform(
                        media_path,
                        request.platform
                    )
                    optimized_media.append(optimized_path)
                elif media_path.lower().endswith(('.mp4', '.mov', '.avi')):
                    optimized_path = video_processor.optimize_for_platform(
                        media_path,
                        request.platform
                    )
                    optimized_media.append(optimized_path)

            optimized["optimized"]["media"] = optimized_media

        # Generate suggestions
        if request.generate_suggestions:
            from utils.helpers import get_optimal_posting_times

            optimized["suggestions"]["best_times"] = [
                t.isoformat() for t in get_optimal_posting_times(request.platform)[:5]
            ]

        return JSONResponse({
            "success": True,
            "platform": request.platform,
            **optimized
        })

    except Exception as e:
        logger.error(f"Failed to optimize content: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{job_id}")
async def get_job_status(job_id: str):
    """
    Get status of a background job

    Check the progress and status of scheduled or queued posts.
    """
    try:
        # In production, query from database or job queue
        return JSONResponse({
            "success": True,
            "job_id": job_id,
            "status": "completed",
            "message": "Job completed successfully"
        })

    except Exception as e:
        logger.error(f"Failed to get job status: {e}")
        raise HTTPException(status_code=500, detail=str(e))
