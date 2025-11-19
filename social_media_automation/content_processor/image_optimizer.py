"""
Image optimization and processing for social media platforms
"""
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageEnhance
from typing import Optional, Tuple, List
from pathlib import Path
import io

from config.settings import settings
from config.platform_configs import platform_configs
from utils.helpers import sanitize_filename, format_file_size
from loguru import logger


class ImageOptimizer:
    """Handle image optimization for social media platforms"""

    def __init__(self):
        self.output_dir = settings.MEDIA_DIR / "processed"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def optimize_for_platform(
        self,
        image_path: str,
        platform: str,
        output_name: Optional[str] = None,
        target_aspect_ratio: Optional[Tuple[int, int]] = None
    ) -> str:
        """Optimize image for specific platform requirements"""
        try:
            # Get platform config
            platform_config = platform_configs.get_platform_config(platform)
            if not platform_config:
                raise ValueError(f"Platform {platform} not supported")

            image_spec = platform_config.get("image_spec")

            # Load image
            img = Image.open(image_path)

            # Convert RGBA to RGB if necessary
            if img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background

            # Resize if needed
            max_width = image_spec.max_width
            max_height = image_spec.max_height

            # Apply aspect ratio if specified
            if target_aspect_ratio:
                img = self.crop_to_aspect_ratio(img, target_aspect_ratio)
            elif image_spec.aspect_ratios:
                # Use first recommended aspect ratio
                img = self.crop_to_aspect_ratio(img, image_spec.aspect_ratios[0])

            # Resize to max dimensions
            img = self.resize_image(img, max_width, max_height)

            # Compress to meet size requirements
            max_size_bytes = int(image_spec.max_size_mb * 1024 * 1024)

            # Generate output filename
            if not output_name:
                output_name = f"{platform}_{Path(image_path).stem}_optimized.jpg"

            output_path = self.output_dir / sanitize_filename(output_name)

            # Save with optimization
            img.save(
                output_path,
                "JPEG",
                quality=settings.IMAGE_QUALITY,
                optimize=True,
                progressive=True
            )

            # Check file size and reduce quality if needed
            while output_path.stat().st_size > max_size_bytes and settings.IMAGE_QUALITY > 60:
                settings.IMAGE_QUALITY -= 5
                img.save(
                    output_path,
                    "JPEG",
                    quality=settings.IMAGE_QUALITY,
                    optimize=True
                )

            logger.info(
                f"Image optimized for {platform}: {format_file_size(output_path.stat().st_size)}"
            )

            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to optimize image for {platform}: {e}")
            raise

    def resize_image(
        self,
        img: Image.Image,
        max_width: int,
        max_height: int,
        maintain_aspect: bool = True
    ) -> Image.Image:
        """Resize image to fit within max dimensions"""
        if not maintain_aspect:
            return img.resize((max_width, max_height), Image.Resampling.LANCZOS)

        # Calculate new dimensions maintaining aspect ratio
        width, height = img.size

        if width <= max_width and height <= max_height:
            return img

        ratio = min(max_width / width, max_height / height)
        new_width = int(width * ratio)
        new_height = int(height * ratio)

        return img.resize((new_width, new_height), Image.Resampling.LANCZOS)

    def crop_to_aspect_ratio(
        self,
        img: Image.Image,
        aspect_ratio: Tuple[int, int]
    ) -> Image.Image:
        """Crop image to specific aspect ratio"""
        target_ratio = aspect_ratio[0] / aspect_ratio[1]
        width, height = img.size
        current_ratio = width / height

        if abs(current_ratio - target_ratio) < 0.01:
            return img

        if current_ratio > target_ratio:
            # Image is too wide
            new_width = int(height * target_ratio)
            left = (width - new_width) // 2
            img = img.crop((left, 0, left + new_width, height))
        else:
            # Image is too tall
            new_height = int(width / target_ratio)
            top = (height - new_height) // 2
            img = img.crop((0, top, width, top + new_height))

        return img

    def add_watermark(
        self,
        image_path: str,
        watermark_text: str,
        position: str = "bottom-right",
        opacity: float = 0.5,
        font_size: int = 36
    ) -> str:
        """Add watermark to image"""
        try:
            img = Image.open(image_path)

            # Create watermark layer
            watermark = Image.new('RGBA', img.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(watermark)

            # Try to use a nice font, fallback to default
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
            except:
                font = ImageFont.load_default()

            # Calculate text position
            bbox = draw.textbbox((0, 0), watermark_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            margin = 20
            if position == "bottom-right":
                x = img.width - text_width - margin
                y = img.height - text_height - margin
            elif position == "bottom-left":
                x = margin
                y = img.height - text_height - margin
            elif position == "top-right":
                x = img.width - text_width - margin
                y = margin
            elif position == "top-left":
                x = margin
                y = margin
            else:  # center
                x = (img.width - text_width) // 2
                y = (img.height - text_height) // 2

            # Draw watermark
            alpha = int(255 * opacity)
            draw.text((x, y), watermark_text, font=font, fill=(255, 255, 255, alpha))

            # Composite watermark onto image
            if img.mode != 'RGBA':
                img = img.convert('RGBA')

            watermarked = Image.alpha_composite(img, watermark)

            # Save
            output_path = self.output_dir / f"{Path(image_path).stem}_watermarked.png"
            watermarked.save(output_path)

            logger.info(f"Watermark added to image: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to add watermark: {e}")
            raise

    def create_collage(
        self,
        image_paths: List[str],
        layout: str = "grid",
        spacing: int = 10,
        background_color: Tuple[int, int, int] = (255, 255, 255)
    ) -> str:
        """Create a collage from multiple images"""
        try:
            images = [Image.open(path) for path in image_paths]

            if layout == "grid":
                # Calculate grid dimensions
                n = len(images)
                cols = int(n ** 0.5)
                rows = (n + cols - 1) // cols

                # Get max dimensions
                max_width = max(img.width for img in images)
                max_height = max(img.height for img in images)

                # Resize all images to same size
                images = [
                    img.resize((max_width, max_height), Image.Resampling.LANCZOS)
                    for img in images
                ]

                # Create collage
                collage_width = cols * max_width + (cols + 1) * spacing
                collage_height = rows * max_height + (rows + 1) * spacing

                collage = Image.new('RGB', (collage_width, collage_height), background_color)

                for idx, img in enumerate(images):
                    row = idx // cols
                    col = idx % cols
                    x = col * max_width + (col + 1) * spacing
                    y = row * max_height + (row + 1) * spacing
                    collage.paste(img, (x, y))

            elif layout == "horizontal":
                # Stack images horizontally
                total_width = sum(img.width for img in images) + (len(images) + 1) * spacing
                max_height = max(img.height for img in images)

                collage = Image.new('RGB', (total_width, max_height + 2 * spacing), background_color)

                x_offset = spacing
                for img in images:
                    y_offset = (max_height - img.height) // 2 + spacing
                    collage.paste(img, (x_offset, y_offset))
                    x_offset += img.width + spacing

            elif layout == "vertical":
                # Stack images vertically
                max_width = max(img.width for img in images)
                total_height = sum(img.height for img in images) + (len(images) + 1) * spacing

                collage = Image.new('RGB', (max_width + 2 * spacing, total_height), background_color)

                y_offset = spacing
                for img in images:
                    x_offset = (max_width - img.width) // 2 + spacing
                    collage.paste(img, (x_offset, y_offset))
                    y_offset += img.height + spacing

            # Save collage
            output_path = self.output_dir / f"collage_{len(images)}_images.jpg"
            collage.save(output_path, quality=settings.IMAGE_QUALITY)

            logger.info(f"Collage created: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to create collage: {e}")
            raise

    def enhance_image(
        self,
        image_path: str,
        brightness: float = 1.0,
        contrast: float = 1.0,
        saturation: float = 1.0,
        sharpness: float = 1.0
    ) -> str:
        """Enhance image with brightness, contrast, saturation adjustments"""
        try:
            img = Image.open(image_path)

            # Apply enhancements
            if brightness != 1.0:
                enhancer = ImageEnhance.Brightness(img)
                img = enhancer.enhance(brightness)

            if contrast != 1.0:
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(contrast)

            if saturation != 1.0:
                enhancer = ImageEnhance.Color(img)
                img = enhancer.enhance(saturation)

            if sharpness != 1.0:
                enhancer = ImageEnhance.Sharpness(img)
                img = enhancer.enhance(sharpness)

            # Save enhanced image
            output_path = self.output_dir / f"{Path(image_path).stem}_enhanced.jpg"
            img.save(output_path, quality=settings.IMAGE_QUALITY)

            logger.info(f"Image enhanced: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to enhance image: {e}")
            raise

    def convert_format(
        self,
        image_path: str,
        output_format: str = "JPEG"
    ) -> str:
        """Convert image to different format"""
        try:
            img = Image.open(image_path)

            # Convert RGBA to RGB for JPEG
            if output_format.upper() == "JPEG" and img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                if img.mode == 'RGBA':
                    background.paste(img, mask=img.split()[-1])
                    img = background

            # Save in new format
            ext = output_format.lower()
            if ext == "jpeg":
                ext = "jpg"

            output_path = self.output_dir / f"{Path(image_path).stem}.{ext}"
            img.save(output_path, format=output_format.upper())

            logger.info(f"Image converted to {output_format}: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Failed to convert image format: {e}")
            raise


# Singleton instance
image_optimizer = ImageOptimizer()
