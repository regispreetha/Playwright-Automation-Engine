"""
Video processing and optimization for social media platforms
"""
import subprocess
import json
from typing import Optional, Tuple, Dict
from pathlib import Path
import tempfile

from config.settings import settings
from config.platform_configs import platform_configs
from utils.helpers import sanitize_filename, format_file_size
from loguru import logger


class VideoProcessor:
    """Handle video processing and optimization for social media"""

    def __init__(self):
        self.output_dir = settings.MEDIA_DIR / "processed"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def get_video_info(self, video_path: str) -> Dict:
        """Get video metadata using ffprobe"""
        try:
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                video_path
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)

            # Extract relevant information
            video_stream = next(
                (s for s in info['streams'] if s['codec_type'] == 'video'),
                None
            )

            if not video_stream:
                raise ValueError("No video stream found")

            duration = float(info['format'].get('duration', 0))
            width = int(video_stream.get('width', 0))
            height = int(video_stream.get('height', 0))
            fps = eval(video_stream.get('r_frame_rate', '30/1'))
            codec = video_stream.get('codec_name', 'unknown')
            bitrate = int(info['format'].get('bit_rate', 0))

            return {
                'duration': duration,
                'width': width,
                'height': height,
                'fps': fps,
                'codec': codec,
                'bitrate': bitrate,
                'size': int(info['format'].get('size', 0))
            }

        except Exception as e:
            logger.error(f"Failed to get video info: {e}")
            raise

    def optimize_for_platform(
        self,
        video_path: str,
        platform: str,
        output_name: Optional[str] = None,
        target_resolution: Optional[Tuple[int, int]] = None,
        target_aspect_ratio: Optional[Tuple[int, int]] = None
    ) -> str:
        """Optimize video for specific platform requirements"""
        try:
            # Get platform config
            platform_config = platform_configs.get_platform_config(platform)
            if not platform_config:
                raise ValueError(f"Platform {platform} not supported")

            video_spec = platform_config.get("video_spec")
            if not video_spec:
                raise ValueError(f"No video spec for {platform}")

            # Get current video info
            video_info = self.get_video_info(video_path)

            # Generate output filename
            if not output_name:
                output_name = f"{platform}_{Path(video_path).stem}_optimized.mp4"

            output_path = self.output_dir / sanitize_filename(output_name)

            # Build ffmpeg command
            cmd = ['ffmpeg', '-i', video_path, '-y']

            # Set video codec
            cmd.extend(['-c:v', settings.VIDEO_CODEC])

            # Set audio codec
            cmd.extend(['-c:a', 'aac', '-b:a', '128k'])

            # Set resolution
            if target_resolution:
                width, height = target_resolution
            else:
                width, height = video_spec.recommended_resolution

            # Apply aspect ratio cropping if needed
            if target_aspect_ratio:
                target_ratio = target_aspect_ratio[0] / target_aspect_ratio[1]
                current_ratio = video_info['width'] / video_info['height']

                if abs(current_ratio - target_ratio) > 0.01:
                    # Need to crop
                    if current_ratio > target_ratio:
                        # Video is too wide
                        new_width = int(video_info['height'] * target_ratio)
                        crop_x = (video_info['width'] - new_width) // 2
                        filter_complex = f"crop={new_width}:{video_info['height']}:{crop_x}:0,scale={width}:{height}"
                    else:
                        # Video is too tall
                        new_height = int(video_info['width'] / target_ratio)
                        crop_y = (video_info['height'] - new_height) // 2
                        filter_complex = f"crop={video_info['width']}:{new_height}:0:{crop_y},scale={width}:{height}"

                    cmd.extend(['-vf', filter_complex])
                else:
                    cmd.extend(['-vf', f'scale={width}:{height}'])
            else:
                cmd.extend(['-vf', f'scale={width}:{height}'])

            # Set bitrate
            cmd.extend(['-b:v', settings.VIDEO_BITRATE])

            # Set FPS if needed
            max_fps = video_spec.max_fps
            if video_info['fps'] > max_fps:
                cmd.extend(['-r', str(max_fps)])

            # Trim duration if exceeds max
            if video_info['duration'] > video_spec.max_duration:
                cmd.extend(['-t', str(video_spec.max_duration)])

            # Set output format
            cmd.extend([
                '-movflags', '+faststart',  # Enable streaming
                '-preset', 'medium',
                '-pix_fmt', 'yuv420p',  # Compatibility
                str(output_path)
            ])

            # Run ffmpeg
            logger.info(f"Processing video with command: {' '.join(cmd)}")
            subprocess.run(cmd, check=True, capture_output=True)

            # Check file size
            output_size = output_path.stat().st_size
            max_size = int(video_spec.max_size_mb * 1024 * 1024)

            if output_size > max_size:
                logger.warning(f"Video size ({format_file_size(output_size)}) exceeds limit ({format_file_size(max_size)})")
                # Re-encode with lower bitrate
                lower_bitrate = int(float(settings.VIDEO_BITRATE.rstrip('M')) * 0.7)
                return self._compress_video(video_path, platform, f"{lower_bitrate}M", output_name)

            logger.info(
                f"Video optimized for {platform}: {format_file_size(output_size)}, "
                f"duration: {self.get_video_info(str(output_path))['duration']:.1f}s"
            )

            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to optimize video for {platform}: {e}")
            raise

    def _compress_video(
        self,
        video_path: str,
        platform: str,
        bitrate: str,
        output_name: str
    ) -> str:
        """Compress video to reduce file size"""
        output_path = self.output_dir / f"compressed_{output_name}"

        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-c:v', settings.VIDEO_CODEC,
            '-b:v', bitrate,
            '-c:a', 'aac',
            '-b:a', '96k',
            '-movflags', '+faststart',
            '-preset', 'slow',
            '-y',
            str(output_path)
        ]

        subprocess.run(cmd, check=True, capture_output=True)
        logger.info(f"Video compressed: {format_file_size(output_path.stat().st_size)}")

        return str(output_path)

    def extract_thumbnail(
        self,
        video_path: str,
        timestamp: float = 1.0,
        output_name: Optional[str] = None
    ) -> str:
        """Extract thumbnail from video at specified timestamp"""
        try:
            if not output_name:
                output_name = f"{Path(video_path).stem}_thumbnail.jpg"

            output_path = self.output_dir / sanitize_filename(output_name)

            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-ss', str(timestamp),
                '-vframes', '1',
                '-q:v', '2',
                '-y',
                str(output_path)
            ]

            subprocess.run(cmd, check=True, capture_output=True)

            logger.info(f"Thumbnail extracted: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to extract thumbnail: {e}")
            raise

    def add_subtitles(
        self,
        video_path: str,
        subtitle_file: str,
        output_name: Optional[str] = None
    ) -> str:
        """Add subtitles to video"""
        try:
            if not output_name:
                output_name = f"{Path(video_path).stem}_subtitled.mp4"

            output_path = self.output_dir / sanitize_filename(output_name)

            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-vf', f"subtitles={subtitle_file}",
                '-c:a', 'copy',
                '-y',
                str(output_path)
            ]

            subprocess.run(cmd, check=True, capture_output=True)

            logger.info(f"Subtitles added: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to add subtitles: {e}")
            raise

    def trim_video(
        self,
        video_path: str,
        start_time: float,
        duration: float,
        output_name: Optional[str] = None
    ) -> str:
        """Trim video to specified duration"""
        try:
            if not output_name:
                output_name = f"{Path(video_path).stem}_trimmed.mp4"

            output_path = self.output_dir / sanitize_filename(output_name)

            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-ss', str(start_time),
                '-t', str(duration),
                '-c', 'copy',
                '-y',
                str(output_path)
            ]

            subprocess.run(cmd, check=True, capture_output=True)

            logger.info(f"Video trimmed: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to trim video: {e}")
            raise

    def merge_videos(
        self,
        video_paths: list,
        output_name: Optional[str] = None
    ) -> str:
        """Merge multiple videos into one"""
        try:
            if not output_name:
                output_name = f"merged_{len(video_paths)}_videos.mp4"

            output_path = self.output_dir / sanitize_filename(output_name)

            # Create temporary file list
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
                for video_path in video_paths:
                    f.write(f"file '{Path(video_path).absolute()}'\n")
                list_file = f.name

            try:
                cmd = [
                    'ffmpeg',
                    '-f', 'concat',
                    '-safe', '0',
                    '-i', list_file,
                    '-c', 'copy',
                    '-y',
                    str(output_path)
                ]

                subprocess.run(cmd, check=True, capture_output=True)

                logger.info(f"Videos merged: {output_path}")
                return str(output_path)

            finally:
                Path(list_file).unlink()

        except Exception as e:
            logger.error(f"Failed to merge videos: {e}")
            raise

    def add_watermark(
        self,
        video_path: str,
        watermark_image: str,
        position: str = "bottom-right",
        output_name: Optional[str] = None
    ) -> str:
        """Add watermark image to video"""
        try:
            if not output_name:
                output_name = f"{Path(video_path).stem}_watermarked.mp4"

            output_path = self.output_dir / sanitize_filename(output_name)

            # Determine overlay position
            if position == "bottom-right":
                overlay_pos = "main_w-overlay_w-10:main_h-overlay_h-10"
            elif position == "bottom-left":
                overlay_pos = "10:main_h-overlay_h-10"
            elif position == "top-right":
                overlay_pos = "main_w-overlay_w-10:10"
            elif position == "top-left":
                overlay_pos = "10:10"
            else:  # center
                overlay_pos = "(main_w-overlay_w)/2:(main_h-overlay_h)/2"

            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-i', watermark_image,
                '-filter_complex', f"overlay={overlay_pos}",
                '-codec:a', 'copy',
                '-y',
                str(output_path)
            ]

            subprocess.run(cmd, check=True, capture_output=True)

            logger.info(f"Watermark added to video: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to add watermark to video: {e}")
            raise

    def convert_to_format(
        self,
        video_path: str,
        output_format: str = "mp4",
        output_name: Optional[str] = None
    ) -> str:
        """Convert video to different format"""
        try:
            if not output_name:
                output_name = f"{Path(video_path).stem}.{output_format}"

            output_path = self.output_dir / sanitize_filename(output_name)

            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-c:v', settings.VIDEO_CODEC,
                '-c:a', 'aac',
                '-y',
                str(output_path)
            ]

            subprocess.run(cmd, check=True, capture_output=True)

            logger.info(f"Video converted to {output_format}: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to convert video format: {e}")
            raise


# Singleton instance
video_processor = VideoProcessor()
