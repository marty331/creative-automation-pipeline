import io
import structlog
from typing import Dict, Optional
import re
from PIL import Image

import numpy as np

from app.config import settings
from app.models.campaign import ComplianceCheck

logger = structlog.get_logger()


class ComplianceService:
    """Service for brand and legal compliance checking"""

    def __init__(self):
        self.prohibited_words = [
            word.strip().lower() for word in settings.prohibited_words
        ]
        self.brand_colors = settings.brand_colors

    async def check_brand_compliance(
        self,
        image_bytes: bytes,
        copy_text: str,
        brand_guidelines: Optional[Dict] = None,
    ) -> ComplianceCheck:
        """
        Check brand compliance for image and copy

        Args:
            image_bytes: Image to check
            copy_text: Copy text to check
            brand_guidelines: Custom brand guidelines

        Returns:
            ComplianceCheck object with results
        """
        try:
            logger.info("checking_brand_compliance", copy_length=len(copy_text))

            compliance_score = 0.0
            issues = []
            suggestions = []

            logo_score = await self._check_logo_presence(image_bytes)
            compliance_score += logo_score * 0.3

            if logo_score < 0.5:
                issues.append("Logo may not be visible or prominent enough")
                suggestions.append("Ensure brand logo is clearly visible")

            color_score = await self._check_brand_colors(image_bytes)
            compliance_score += color_score * 0.2

            if color_score < 0.6:
                issues.append("Brand colors not prominently featured")
                suggestions.append("Use more brand-consistent colors")

            copy_score = await self._check_copy_style(copy_text, brand_guidelines)
            compliance_score += copy_score * 0.3

            if copy_score < 0.7:
                issues.append("Copy style may not match brand voice")
                suggestions.append("Review copy for brand voice consistency")

            clarity_score = await self._check_message_clarity(copy_text)
            compliance_score += clarity_score * 0.2

            if clarity_score < 0.6:
                issues.append("Message could be clearer or more concise")
                suggestions.append("Simplify and clarify the main message")

            if compliance_score >= 0.8:
                status = "passed"
            elif compliance_score >= 0.6:
                status = "warning"
            else:
                status = "failed"

            details = f"Brand compliance score: {compliance_score:.2f}. Issues: {'; '.join(issues) if issues else 'None'}"

            logger.info(
                "brand_compliance_checked",
                score=compliance_score,
                status=status,
                issues_count=len(issues),
            )

            return ComplianceCheck(
                check_type="brand",
                status=status,
                score=compliance_score,
                details=details,
                suggestions=suggestions,
            )

        except Exception as e:
            logger.error("brand_compliance_check_failed", error=str(e), exc_info=True)
            return ComplianceCheck(
                check_type="brand",
                status="warning",
                score=0.5,
                details=f"Brand compliance check failed: {str(e)}",
                suggestions=["Manual review recommended"],
            )

    async def check_legal_compliance(self, copy_text: str) -> ComplianceCheck:
        """
        Check legal compliance for copy text

        Args:
            copy_text: Text to check for legal compliance

        Returns:
            ComplianceCheck object with results
        """
        try:
            logger.info("checking_legal_compliance", text_length=len(copy_text))

            issues = []
            suggestions = []

            text_lower = copy_text.lower() if copy_text is str else copy_text[0].lower()

            prohibited_found = []
            for word in self.prohibited_words:
                if word in text_lower:
                    prohibited_found.append(word)

            if prohibited_found:
                issues.extend(
                    [f"Contains prohibited term: '{word}'" for word in prohibited_found]
                )
                suggestions.append(
                    "Remove or replace prohibited terms with compliant alternatives"
                )

            risky_patterns = [
                (
                    r"\b100%\s*(safe|effective|guaranteed)\b",
                    "Absolute claims may require substantiation",
                ),
                (
                    r"\bno\s*(side\s*effects|risk)\b",
                    "Claims about safety require careful consideration",
                ),
                (
                    r"\binstant(ly)?\s*(works?|results?)\b",
                    "Instant result claims may need qualification",
                ),
                (
                    r"\bfree\s*money\b",
                    "Financial promises may violate advertising standards",
                ),
                (
                    r"\bbest\s*(in|on)\s*(market|world)\b",
                    "Superlative claims may need substantiation",
                ),
            ]

            for pattern, warning in risky_patterns:
                if re.search(pattern, text_lower):
                    issues.append(warning)
                    suggestions.append(
                        "Consider qualifying claims with appropriate disclaimers"
                    )

            if any(
                word in text_lower
                for word in ["results", "performance", "effectiveness"]
            ):
                if (
                    "results may vary" not in text_lower
                    and "individual results" not in text_lower
                ):
                    issues.append("May benefit from results disclaimer")
                    suggestions.append(
                        "Consider adding 'Results may vary' or similar disclaimer"
                    )

            if not issues:
                compliance_score = 1.0
                status = "passed"
            elif len(issues) <= 2:
                compliance_score = 0.7
                status = "warning"
            else:
                compliance_score = 0.3
                status = "failed"

            details = f"Legal compliance score: {compliance_score:.2f}. Issues: {'; '.join(issues) if issues else 'None'}"

            logger.info(
                "legal_compliance_checked",
                score=compliance_score,
                status=status,
                issues_count=len(issues),
                prohibited_found=len(prohibited_found),
            )

            return ComplianceCheck(
                check_type="legal",
                status=status,
                score=compliance_score,
                details=details,
                suggestions=suggestions,
            )

        except Exception as e:
            logger.error("legal_compliance_check_failed", error=str(e), exc_info=True)
            return ComplianceCheck(
                check_type="legal",
                status="warning",
                score=0.5,
                details=f"Legal compliance check failed: {str(e)}",
                suggestions=["Manual legal review recommended"],
            )

    async def check_image_quality(self, image_bytes: bytes) -> ComplianceCheck:
        """
        Check image quality standards

        Args:
            image_bytes: Image to check

        Returns:
            ComplianceCheck object with results
        """
        try:
            logger.info("checking_image_quality", image_size=len(image_bytes))

            image = Image.open(io.BytesIO(image_bytes))

            issues = []
            suggestions = []
            quality_score = 1.0

            width, height = image.size
            min_dimension = 400
            recommended_dimension = 1080

            if min(width, height) < min_dimension:
                issues.append(f"Image resolution too low ({width}x{height})")
                suggestions.append(
                    f"Use images with minimum {min_dimension}px on shortest side"
                )
                quality_score -= 0.3
            elif min(width, height) < recommended_dimension:
                issues.append(f"Image resolution below recommended ({width}x{height})")
                suggestions.append(
                    f"For best quality, use images with {recommended_dimension}px+ on shortest side"
                )
                quality_score -= 0.1

            max_size = settings.max_image_size
            if len(image_bytes) > max_size:
                issues.append(f"Image file size too large ({len(image_bytes)} bytes)")
                suggestions.append(f"Compress image to under {max_size} bytes")
                quality_score -= 0.2

            if image.format not in ["JPEG", "PNG", "WEBP"]:
                issues.append(f"Unsupported image format: {image.format}")
                suggestions.append("Use JPEG, PNG, or WEBP format")
                quality_score -= 0.2

            # Basic image quality checks
            if image.mode in ["RGB", "RGBA"]:
                avg_brightness = np.array(image.convert("L")).mean()

                if avg_brightness < 30:
                    issues.append("Image appears too dark")
                    suggestions.append(
                        "Increase image brightness for better visibility"
                    )
                    quality_score -= 0.1
                elif avg_brightness > 220:
                    issues.append("Image appears overexposed")
                    suggestions.append("Reduce image brightness for better contrast")
                    quality_score -= 0.1

            quality_score = max(0.0, quality_score)

            if quality_score >= 0.8:
                status = "passed"
            elif quality_score >= 0.6:
                status = "warning"
            else:
                status = "failed"

            details = f"Image quality score: {quality_score:.2f}. Resolution: {width}x{height}. Issues: {'; '.join(issues) if issues else 'None'}"

            logger.info(
                "image_quality_checked",
                score=quality_score,
                status=status,
                dimensions=(width, height),
                issues_count=len(issues),
            )

            return ComplianceCheck(
                check_type="quality",
                status=status,
                score=quality_score,
                details=details,
                suggestions=suggestions,
            )

        except Exception as e:
            logger.error("image_quality_check_failed", error=str(e), exc_info=True)
            return ComplianceCheck(
                check_type="quality",
                status="warning",
                score=0.5,
                details=f"Image quality check failed: {str(e)}",
                suggestions=["Manual quality review recommended"],
            )

    async def _check_logo_presence(self, image_bytes: bytes) -> float:
        """
        Check for logo presence in image (simplified implementation)
        In production, this would use computer vision/ML
        """
        try:
            image = Image.open(io.BytesIO(image_bytes))

            # Simplified check - look for high contrast areas that might be logos
            # In reality, you'd use template matching or trained models

            gray = image.convert("L")
            gray_array = np.array(gray)
            edges = np.abs(np.gradient(gray_array.astype(float)))
            edge_density = np.sum(edges) / gray_array.size

            logo_score = min(1.0, edge_density / 50.0)

            return logo_score

        except Exception:
            return 0.5

    async def _check_brand_colors(self, image_bytes: bytes) -> float:
        """
        Check if brand colors are present in the image
        """
        try:
            image = Image.open(io.BytesIO(image_bytes))

            if image.mode != "RGB":
                image = image.convert("RGB")

            image_array = np.array(image)
            pixels = image_array.reshape(-1, 3)

            sample_size = min(10000, len(pixels))
            sampled_pixels = pixels[
                np.random.choice(len(pixels), sample_size, replace=False)
            ]

            brand_rgb_colors = []
            for hex_color in self.brand_colors:
                hex_color = hex_color.lstrip("#")
                rgb = tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))
                brand_rgb_colors.append(rgb)

            color_matches = 0
            tolerance = 50

            for pixel in sampled_pixels:
                for brand_color in brand_rgb_colors:
                    distance = np.sqrt(
                        sum((pixel[i] - brand_color[i]) ** 2 for i in range(3))
                    )
                    if distance <= tolerance:
                        color_matches += 1
                        break

            color_score = color_matches / sample_size

            return min(1.0, color_score * 3)

        except Exception:
            return 0.5

    async def _check_copy_style(
        self, copy_text: str, brand_guidelines: Optional[Dict] = None
    ) -> float:
        """
        Check if copy matches brand voice and style
        """
        try:
            style_score = 1.0

            sentences = copy_text.split(".")
            avg_sentence_length = sum(len(s.split()) for s in sentences) / max(
                len(sentences), 1
            )

            if avg_sentence_length < 3 or avg_sentence_length > 20:
                style_score -= 0.2

            caps_ratio = sum(1 for c in copy_text if c.isupper()) / max(
                len(copy_text), 1
            )
            if caps_ratio > 0.3:
                style_score -= 0.3

            if copy_text.count("!") > 3:
                style_score -= 0.2

            if brand_guidelines:
                if "tone" in brand_guidelines:
                    tone = brand_guidelines["tone"].lower()
                    if tone == "professional" and (
                        "awesome" in copy_text.lower() or "amazing" in copy_text.lower()
                    ):
                        style_score -= 0.2

                if "preferred_words" in brand_guidelines:
                    preferred_count = sum(
                        1
                        for word in brand_guidelines["preferred_words"]
                        if word.lower() in copy_text.lower()
                    )
                    if preferred_count == 0:
                        style_score -= 0.1

            return max(0.0, style_score)

        except Exception:
            return 0.7

    async def _check_message_clarity(self, copy_text: str) -> float:
        """
        Check message clarity and readability
        """
        try:
            clarity_score = 1.0

            words = copy_text.split()
            word_count = len(words)

            if word_count > 50:
                clarity_score -= 0.3
            elif word_count > 30:
                clarity_score -= 0.1

            complex_words = [w for w in words if len(w) > 12]
            if len(complex_words) / max(word_count, 1) > 0.2:
                clarity_score -= 0.2

            cta_words = [
                "buy",
                "shop",
                "get",
                "try",
                "discover",
                "learn",
                "visit",
                "order",
                "download",
                "subscribe",
            ]
            has_cta = any(word.lower() in copy_text.lower() for word in cta_words)
            if not has_cta:
                clarity_score -= 0.2

            return max(0.0, clarity_score)

        except Exception:
            return 0.7
