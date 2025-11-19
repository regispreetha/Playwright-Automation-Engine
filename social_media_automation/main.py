"""
Main FastAPI application for Social Media Automation System
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
import uvicorn
from pathlib import Path
import aiofiles

from config.settings import settings
from n8n_integration.api_endpoints import router as n8n_router
from analytics.performance_tracker import performance_tracker
from loguru import logger
import sys

# Configure logging
logger.remove()
logger.add(
    sys.stderr,
    format=settings.LOG_FORMAT,
    level=settings.LOG_LEVEL
)
logger.add(
    settings.LOG_DIR / "app.log",
    rotation=settings.LOG_ROTATION,
    retention=settings.LOG_RETENTION,
    format=settings.LOG_FORMAT,
    level=settings.LOG_LEVEL
)

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Comprehensive social media automation system with n8n integration",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

# Include n8n integration router
app.include_router(n8n_router, prefix=settings.API_PREFIX)


# Request/Response Models
class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: datetime


class PostRequest(BaseModel):
    platform: str = Field(..., description="Social media platform")
    text: Optional[str] = Field(None, description="Post text content")
    media_urls: Optional[List[str]] = Field(None, description="List of media URLs or file paths")
    account_id: str = Field("default", description="Account identifier")
    post_type: Optional[str] = Field("feed", description="Type of post (feed, story, reel, etc.)")
    metadata: Optional[Dict[str, Any]] = Field({}, description="Additional platform-specific metadata")


class MultiPostRequest(BaseModel):
    platforms: List[str] = Field(..., description="List of platforms to post to")
    text: Optional[str] = Field(None, description="Post text content")
    media_urls: Optional[List[str]] = Field(None, description="List of media URLs or file paths")
    account_id: str = Field("default", description="Account identifier")
    optimize_per_platform: bool = Field(True, description="Optimize content for each platform")
    metadata: Optional[Dict[str, Any]] = Field({}, description="Additional metadata")


class SchedulePostRequest(BaseModel):
    platform: str
    text: Optional[str] = None
    media_urls: Optional[List[str]] = None
    account_id: str = "default"
    scheduled_time: datetime
    timezone: str = "America/New_York"
    metadata: Optional[Dict[str, Any]] = {}


class ContentOptimizeRequest(BaseModel):
    platform: str
    text: Optional[str] = None
    media_urls: Optional[List[str]] = None
    optimize_hashtags: bool = True
    optimize_images: bool = True
    optimize_videos: bool = True


# API Endpoints
@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint - health check"""
    return HealthResponse(
        status="healthy",
        version=settings.APP_VERSION,
        timestamp=datetime.now()
    )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        version=settings.APP_VERSION,
        timestamp=datetime.now()
    )


@app.post("/api/v1/upload")
async def upload_media(files: List[UploadFile] = File(...)):
    """Upload media files for later use in posts"""
    try:
        uploaded_files = []

        for file in files:
            # Generate unique filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{timestamp}_{file.filename}"
            file_path = settings.MEDIA_DIR / filename

            # Save file
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)

            uploaded_files.append({
                "filename": filename,
                "path": str(file_path),
                "size": len(content)
            })

            logger.info(f"Uploaded file: {filename}")

        return JSONResponse({
            "success": True,
            "files": uploaded_files
        })

    except Exception as e:
        logger.error(f"Failed to upload media: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/platforms")
async def list_platforms():
    """List all supported platforms"""
    from config.platform_configs import platform_configs

    platforms = []
    for platform in platform_configs.get_all_platforms():
        config = platform_configs.get_platform_config(platform)
        platforms.append({
            "name": platform,
            "display_name": config["name"],
            "enabled": getattr(settings, f"ENABLE_{platform.upper()}", True)
        })

    return JSONResponse({
        "platforms": platforms
    })


@app.get("/api/v1/analytics/summary")
async def get_analytics_summary(
    days: int = 7,
    platform: Optional[str] = None
):
    """Get analytics summary"""
    try:
        summary = await performance_tracker.get_summary(days=days, platform=platform)

        return JSONResponse({
            "success": True,
            "data": summary
        })

    except Exception as e:
        logger.error(f"Failed to get analytics summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug mode: {settings.DEBUG}")

    # Initialize browser manager if needed
    from browser_manager.playwright_wrapper import browser_manager
    await browser_manager.initialize()

    logger.info("Application startup complete")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown"""
    logger.info("Shutting down application...")

    # Cleanup browser resources
    from browser_manager.playwright_wrapper import browser_manager
    await browser_manager.close_all()

    logger.info("Application shutdown complete")


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": str(exc),
            "type": type(exc).__name__
        }
    )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
