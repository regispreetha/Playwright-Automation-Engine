"""
Performance tracking and analytics system
"""
import json
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

from config.settings import settings
from loguru import logger


class PerformanceTracker:
    """Track and analyze post performance across platforms"""

    def __init__(self):
        self.analytics_file = settings.STORAGE_DIR / "analytics.json"
        self.analytics_data = self._load_analytics()

    def _load_analytics(self) -> Dict:
        """Load analytics data from file"""
        try:
            if self.analytics_file.exists():
                with open(self.analytics_file, 'r') as f:
                    return json.load(f)
            return {
                "posts": {},
                "platform_stats": {},
                "daily_stats": {}
            }
        except Exception as e:
            logger.error(f"Failed to load analytics: {e}")
            return {
                "posts": {},
                "platform_stats": {},
                "daily_stats": {}
            }

    def _save_analytics(self):
        """Save analytics data to file"""
        try:
            with open(self.analytics_file, 'w') as f:
                json.dump(self.analytics_data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save analytics: {e}")

    async def track_post(
        self,
        platform: str,
        post_id: Optional[str] = None,
        post_url: Optional[str] = None,
        content_type: str = "feed",
        metadata: Optional[Dict] = None
    ):
        """Track a new post"""
        try:
            post_data = {
                "platform": platform,
                "post_id": post_id,
                "post_url": post_url,
                "content_type": content_type,
                "created_at": datetime.now().isoformat(),
                "metadata": metadata or {},
                "metrics": {
                    "impressions": 0,
                    "engagements": 0,
                    "likes": 0,
                    "comments": 0,
                    "shares": 0,
                    "clicks": 0
                }
            }

            # Store post data
            tracking_id = post_id or f"{platform}_{datetime.now().timestamp()}"
            self.analytics_data["posts"][tracking_id] = post_data

            # Update platform stats
            if platform not in self.analytics_data["platform_stats"]:
                self.analytics_data["platform_stats"][platform] = {
                    "total_posts": 0,
                    "total_impressions": 0,
                    "total_engagements": 0,
                    "content_types": defaultdict(int)
                }

            self.analytics_data["platform_stats"][platform]["total_posts"] += 1
            self.analytics_data["platform_stats"][platform]["content_types"][content_type] += 1

            # Update daily stats
            today = datetime.now().strftime("%Y-%m-%d")
            if today not in self.analytics_data["daily_stats"]:
                self.analytics_data["daily_stats"][today] = {
                    "posts": 0,
                    "platforms": defaultdict(int)
                }

            self.analytics_data["daily_stats"][today]["posts"] += 1
            self.analytics_data["daily_stats"][today]["platforms"][platform] += 1

            self._save_analytics()

            logger.info(f"Tracked post for {platform}: {tracking_id}")

        except Exception as e:
            logger.error(f"Failed to track post: {e}")

    async def update_post_metrics(
        self,
        post_id: str,
        impressions: Optional[int] = None,
        likes: Optional[int] = None,
        comments: Optional[int] = None,
        shares: Optional[int] = None,
        clicks: Optional[int] = None
    ):
        """Update metrics for a specific post"""
        try:
            if post_id not in self.analytics_data["posts"]:
                logger.warning(f"Post not found: {post_id}")
                return

            post = self.analytics_data["posts"][post_id]
            metrics = post["metrics"]

            if impressions is not None:
                metrics["impressions"] = impressions

            if likes is not None:
                metrics["likes"] = likes

            if comments is not None:
                metrics["comments"] = comments

            if shares is not None:
                metrics["shares"] = shares

            if clicks is not None:
                metrics["clicks"] = clicks

            # Calculate total engagements
            metrics["engagements"] = (
                metrics["likes"] +
                metrics["comments"] +
                metrics["shares"]
            )

            post["updated_at"] = datetime.now().isoformat()

            self._save_analytics()

            logger.info(f"Updated metrics for post: {post_id}")

        except Exception as e:
            logger.error(f"Failed to update post metrics: {e}")

    async def get_post_analytics(self, post_id: str) -> Optional[Dict]:
        """Get analytics for a specific post"""
        try:
            if post_id not in self.analytics_data["posts"]:
                return None

            post = self.analytics_data["posts"][post_id]

            # Calculate engagement rate
            impressions = post["metrics"]["impressions"]
            engagements = post["metrics"]["engagements"]

            engagement_rate = (
                (engagements / impressions * 100)
                if impressions > 0 else 0
            )

            return {
                **post,
                "engagement_rate": round(engagement_rate, 2)
            }

        except Exception as e:
            logger.error(f"Failed to get post analytics: {e}")
            return None

    async def get_platform_stats(self, platform: str) -> Optional[Dict]:
        """Get statistics for a specific platform"""
        try:
            if platform not in self.analytics_data["platform_stats"]:
                return None

            stats = self.analytics_data["platform_stats"][platform]

            # Calculate averages
            total_posts = stats["total_posts"]

            avg_impressions = (
                stats["total_impressions"] / total_posts
                if total_posts > 0 else 0
            )

            avg_engagements = (
                stats["total_engagements"] / total_posts
                if total_posts > 0 else 0
            )

            return {
                **stats,
                "avg_impressions": round(avg_impressions, 2),
                "avg_engagements": round(avg_engagements, 2)
            }

        except Exception as e:
            logger.error(f"Failed to get platform stats: {e}")
            return None

    async def get_summary(
        self,
        days: int = 7,
        platform: Optional[str] = None
    ) -> Dict:
        """Get analytics summary for the past N days"""
        try:
            summary = {
                "period": f"Last {days} days",
                "total_posts": 0,
                "platforms": {},
                "daily_breakdown": [],
                "top_performing": []
            }

            # Get date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            # Iterate through posts
            for post_id, post in self.analytics_data["posts"].items():
                post_date = datetime.fromisoformat(post["created_at"])

                if start_date <= post_date <= end_date:
                    # Filter by platform if specified
                    if platform and post["platform"] != platform:
                        continue

                    summary["total_posts"] += 1

                    # Update platform counts
                    plat = post["platform"]
                    if plat not in summary["platforms"]:
                        summary["platforms"][plat] = {
                            "posts": 0,
                            "impressions": 0,
                            "engagements": 0
                        }

                    summary["platforms"][plat]["posts"] += 1
                    summary["platforms"][plat]["impressions"] += post["metrics"]["impressions"]
                    summary["platforms"][plat]["engagements"] += post["metrics"]["engagements"]

            # Get daily breakdown
            for i in range(days):
                date = (end_date - timedelta(days=i)).strftime("%Y-%m-%d")

                if date in self.analytics_data["daily_stats"]:
                    summary["daily_breakdown"].append({
                        "date": date,
                        **self.analytics_data["daily_stats"][date]
                    })

            # Get top performing posts
            posts_with_metrics = [
                (post_id, post)
                for post_id, post in self.analytics_data["posts"].items()
                if datetime.fromisoformat(post["created_at"]) >= start_date
            ]

            top_posts = sorted(
                posts_with_metrics,
                key=lambda x: x[1]["metrics"]["engagements"],
                reverse=True
            )[:10]

            summary["top_performing"] = [
                {
                    "post_id": post_id,
                    "platform": post["platform"],
                    "content_type": post["content_type"],
                    "engagements": post["metrics"]["engagements"],
                    "post_url": post.get("post_url")
                }
                for post_id, post in top_posts
            ]

            return summary

        except Exception as e:
            logger.error(f"Failed to get analytics summary: {e}")
            return {}

    async def get_best_posting_times(
        self,
        platform: str,
        days: int = 30
    ) -> List[Dict]:
        """Analyze best posting times based on historical performance"""
        try:
            # Get posts from the past N days
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            hourly_performance = defaultdict(lambda: {
                "posts": 0,
                "total_engagements": 0,
                "total_impressions": 0
            })

            for post_id, post in self.analytics_data["posts"].items():
                if post["platform"] != platform:
                    continue

                post_date = datetime.fromisoformat(post["created_at"])

                if start_date <= post_date <= end_date:
                    hour = post_date.hour

                    hourly_performance[hour]["posts"] += 1
                    hourly_performance[hour]["total_engagements"] += post["metrics"]["engagements"]
                    hourly_performance[hour]["total_impressions"] += post["metrics"]["impressions"]

            # Calculate average performance per hour
            best_times = []

            for hour, data in hourly_performance.items():
                if data["posts"] > 0:
                    avg_engagements = data["total_engagements"] / data["posts"]
                    avg_impressions = data["total_impressions"] / data["posts"]

                    best_times.append({
                        "hour": hour,
                        "time": f"{hour:02d}:00",
                        "avg_engagements": round(avg_engagements, 2),
                        "avg_impressions": round(avg_impressions, 2),
                        "sample_size": data["posts"]
                    })

            # Sort by average engagements
            best_times.sort(key=lambda x: x["avg_engagements"], reverse=True)

            return best_times[:5]  # Return top 5 times

        except Exception as e:
            logger.error(f"Failed to get best posting times: {e}")
            return []


# Singleton instance
performance_tracker = PerformanceTracker()
