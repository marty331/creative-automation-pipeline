import io
import structlog
from typing import Optional
import cv2
import numpy as np

from PIL import Image, ImageDraw, ImageFont, ImageEnhance

from app.config import settings
from app.models.campaign import AspectRatio

logger = structlog.get_logger()


class ImageService:
    """Service for image processing and manipulation"""

    def __init__(self):
        self.aspect_ratio_map = {
            AspectRatio.SQUARE: (1, 1),
            AspectRatio.STORY: (9, 16),
            AspectRatio.LANDSCAPE: (16, 9),
            AspectRatio.PORTRAIT: (4, 5),
        }

    async def resize_to_aspect_ratio(
        self, image_bytes: bytes, aspect_ratio: AspectRatio, target_width: int = 1080
    ) -> bytes:
        """
        Resize image to specified aspect ratio while maintaining quality

        Args:
            image_bytes: Original image as bytes
            aspect_ratio: Target aspect ratio
            target_width: Target width in pixels

        Returns:
            Processed image as bytes
        """
        logger.info(
            f"resizing_image", aspect_ratio=aspect_ratio, target_width=target_width
        )
        try:
            image = Image.open(io.BytesIO(image_bytes))
            original_size = image.size

            width_ratio, height_ratio = self.aspect_ratio_map[aspect_ratio]
            target_height = int(target_width * height_ratio / width_ratio)
            target_size = (target_width, target_height)

            logger.info(
                "resizing_image",
                original_size=original_size,
                target_size=target_size,
                aspect_ratio=aspect_ratio,
            )

            img_ratio = image.width / image.height
            target_ratio = width_ratio / height_ratio

            if img_ratio > target_ratio:
                new_width = int(image.height * target_ratio)
                offset = (image.width - new_width) // 2
                crop_box = (offset, 0, offset + new_width, image.height)
            else:
                new_height = int(image.width / target_ratio)
                offset = (image.height - new_height) // 2
                crop_box = (0, offset, image.width, offset + new_height)

            cropped_image = image.crop(crop_box)
            resized_image = cropped_image.resize(target_size, Image.Resampling.LANCZOS)

            if resized_image.mode != "RGB":
                resized_image = resized_image.convert("RGB")

            output_buffer = io.BytesIO()
            resized_image.save(
                output_buffer,
                format="JPEG",
                quality=settings.output_quality,
                optimize=True,
            )

            processed_bytes = output_buffer.getvalue()

            logger.info(
                "image_resized_successfully",
                original_size=len(image_bytes),
                processed_size=len(processed_bytes),
                compression_ratio=round(len(processed_bytes) / len(image_bytes), 2),
            )

            return processed_bytes

        except Exception as e:
            logger.error(
                "image_resize_failed",
                aspect_ratio=aspect_ratio,
                error=str(e),
                exc_info=True,
            )
            raise

    async def add_text_overlay(
        self,
        image_bytes: bytes,
        text: str,
        aspect_ratio: AspectRatio,
        position: str = "bottom",
        font_size: Optional[int] = None,
    ) -> bytes:
        """
        Add text overlay to image

        Args:
            image_bytes: Image as bytes
            text: Text to overlay
            aspect_ratio: Image aspect ratio (affects font sizing)
            position: Text position ("top", "bottom", "center")
            font_size: Custom font size (auto-calculated if None)

        Returns:
            Image with text overlay as bytes
        """
        try:
            if not text:
                return image_bytes

            image = Image.open(io.BytesIO(image_bytes))
            draw = ImageDraw.Draw(image)

            if font_size is None:
                font_size = max(30, min(image.width, image.height) // 20)

            try:
                font = ImageFont.truetype(
                    "/usr/share/fonts/Roboto-VariableFont_wdth,wght.ttf", font_size
                )
            except Exception as e:
                logger.warning(
                    f"custom font load failed: {e}, falling back to default font"
                )
                font = ImageFont.load_default()

            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            x = (image.width - text_width) // 2

            if position == "top":
                y = 50
            elif position == "center":
                y = (image.height - text_height) // 2
            else:  # bottom
                y = image.height - text_height - 50

            padding = 50
            background_box = [
                x - padding,
                y - padding,
                x + text_width + padding,
                y + text_height + padding,
            ]

            overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
            overlay_draw = ImageDraw.Draw(overlay)
            overlay_draw.rectangle(background_box, fill=(0, 0, 0, 128))

            image = Image.alpha_composite(image.convert("RGBA"), overlay)
            draw = ImageDraw.Draw(image)

            draw.text((x, y), text, font=font, fill=(255, 255, 255, 255))

            if image.mode != "RGB":
                image = image.convert("RGB")

            output_buffer = io.BytesIO()
            image.save(
                output_buffer,
                format="JPEG",
                quality=settings.output_quality,
                optimize=True,
            )

            processed_bytes = output_buffer.getvalue()

            logger.info(
                "text_overlay_added",
                text=text,
                position=position,
                font_size=font_size,
                font=font,
            )

            return processed_bytes

        except Exception as e:
            logger.error(
                "text_overlay_failed",
                text=text[:50],
                error=str(e),
                exc_info=True,
            )
            # Return original image if text overlay fails
            return image_bytes

    async def enhance_image_quality(self, image_bytes: bytes) -> bytes:
        """
        Apply image enhancements for better quality

        Args:
            image_bytes: Original image as bytes

        Returns:
            Enhanced image as bytes
        """
        try:
            image = Image.open(io.BytesIO(image_bytes))

            # Apply enhancements
            contrast_enhancer = ImageEnhance.Contrast(image)
            image = contrast_enhancer.enhance(1.1)

            sharpness_enhancer = ImageEnhance.Sharpness(image)
            image = sharpness_enhancer.enhance(1.1)

            color_enhancer = ImageEnhance.Color(image)
            image = color_enhancer.enhance(1.05)

            output_buffer = io.BytesIO()
            image.save(
                output_buffer,
                format="JPEG",
                quality=settings.output_quality,
                optimize=True,
            )

            enhanced_bytes = output_buffer.getvalue()

            logger.info(
                "image_enhanced",
                original_size=len(image_bytes),
                enhanced_size=len(enhanced_bytes),
            )

            return enhanced_bytes

        except Exception as e:
            logger.error("image_enhancement_failed", error=str(e), exc_info=True)
            # Return original image if enhancement fails
            return image_bytes

    async def detect_image_quality_issues(self, image_bytes: bytes) -> dict:
        """
        Detect potential image quality issues using OpenCV

        Args:
            image_bytes: Image as bytes

        Returns:
            Dictionary with quality assessment
        """
        try:
            image = Image.open(io.BytesIO(image_bytes))
            opencv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

            quality_issues = {
                "blur_score": 0.0,
                "brightness_score": 0.0,
                "contrast_score": 0.0,
                "issues": [],
                "overall_quality": "good",
            }

            # Detect blur using Laplacian variance
            gray = cv2.cvtColor(opencv_image, cv2.COLOR_BGR2GRAY)
            blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
            quality_issues["blur_score"] = float(blur_score)

            if blur_score < 100:
                quality_issues["issues"].append("Image appears blurry")

            brightness = np.mean(opencv_image)
            quality_issues["brightness_score"] = float(brightness)

            if brightness < 50:
                quality_issues["issues"].append("Image is too dark")
            elif brightness > 200:
                quality_issues["issues"].append("Image is too bright")

            gray = cv2.cvtColor(opencv_image, cv2.COLOR_BGR2GRAY)
            contrast = gray.std()
            quality_issues["contrast_score"] = float(contrast)

            if contrast < 30:
                quality_issues["issues"].append("Low contrast")

            # Overall quality assessment
            if len(quality_issues["issues"]) == 0:
                quality_issues["overall_quality"] = "excellent"
            elif len(quality_issues["issues"]) <= 2:
                quality_issues["overall_quality"] = "good"
            else:
                quality_issues["overall_quality"] = "poor"

            logger.info(
                "image_quality_assessed",
                blur_score=blur_score,
                brightness=brightness,
                contrast=contrast,
                issues_count=len(quality_issues["issues"]),
            )

            return quality_issues

        except Exception as e:
            logger.error("image_quality_detection_failed", error=str(e), exc_info=True)
            return {
                "blur_score": 0.0,
                "brightness_score": 0.0,
                "contrast_score": 0.0,
                "issues": ["Could not assess image quality"],
                "overall_quality": "unknown",
            }
