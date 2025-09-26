import openai

import structlog
from typing import Dict, Optional, Tuple
import base64
from PIL import Image

from app.config import settings
from app.models.campaign import ProductInfo, TargetAudience

logger = structlog.get_logger()

# Configure OpenAI client
openai.api_key = settings.openai_api_key


class GenAIService:
    """Service for interacting with OpenAI APIs (GPT-4 and DALL-E 3)"""

    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.openai_api_key)

    async def generate_image(
        self,
        product: ProductInfo,
        campaign_message: str,
        target_audience: TargetAudience,
        region: str,
        style_preferences: Optional[Dict] = None,
    ) -> Tuple[bytes, str]:
        """
        Generate hero image using DALL-E 3
        """
        try:
            prompt = self._create_image_prompt(
                product, campaign_message, target_audience, region, style_preferences
            )

            logger.info(
                "generating_image_dalle",
                product=product.name,
                prompt_length=len(prompt),
            )

            response = await self.client.images.generate(
                model=settings.openai_model_dalle,
                prompt=prompt,
                size=settings.dalle_size,
                quality=settings.dalle_quality,
                n=settings.dalle_n,
                response_format="b64_json",
            )

            image_base64 = response.data[0].b64_json
            image_bytes = base64.b64decode(image_base64)

            logger.info(
                "image_generated_successfully",
                product=product.name,
                image_size=len(image_bytes),
            )

            return image_bytes, prompt

        except Exception as e:
            logger.error(
                "image_generation_failed",
                product=product.name,
                error=str(e),
                exc_info=True,
            )
            raise

    def _safe_decode_response(self, response_text: str) -> str:
        """Safely handle response text encoding"""
        if not response_text:
            return ""

        # Ensure proper UTF-8 encoding
        try:
            if isinstance(response_text, str):
                return response_text.encode("utf-8").decode("utf-8")
            else:
                return response_text.decode("utf-8")
        except (UnicodeDecodeError, UnicodeEncodeError, AttributeError):

            return response_text.encode("utf-8", errors="replace").decode("utf-8")

    async def generate_localized_copy(
        self,
        base_message: str,
        product: ProductInfo,
        target_audience: TargetAudience,
        region: str,
        target_language: str = "en",
        from_existing: bool = False,
    ) -> Tuple[str, str]:  # Changed return type annotation
        try:
            prompt = self._create_copy_prompt(
                base_message, product, target_audience, region, target_language
            )

            response = await self.client.chat.completions.create(
                model=settings.openai_model_gpt,
                messages=[
                    {
                        "role": "system",
                        "content": f"You are an expert copywriter specializing in localized social media campaigns. Always respond with valid JSON format regardless of the target language ({target_language}).",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=500,
            )

            raw_response = response.choices[0].message.content

            # Validate and clean response
            if not raw_response or len(raw_response.strip()) < 10:
                raise ValueError(f"Invalid or too short response: {raw_response}")

            # Safe encoding handling
            clean_response = self._safe_decode_response(raw_response)

            # Parse with enhanced method to pull out headline and short_copy
            copy_variants = self._parse_copy_response(clean_response, target_language)

            headline = (
                copy_variants.get("headline", "").strip()
                if type(copy_variants.get("headline")) == str
                else copy_variants.get("headline")[0]
            )
            short_copy = (
                copy_variants.get("short_copy", "").strip()
                if type(copy_variants.get("short_copy")) == str
                else copy_variants.get("short_copy")[0]
            )

            # Validation
            if not headline or headline == "{" or len(headline) < 2:
                logger.warning(
                    "parsing_fallback_triggered",
                    original_headline=headline,
                    language=target_language,
                    raw_response=raw_response[:100],
                )
                headline, short_copy = self._fallback_parse_response(clean_response)

            logger.info(
                "copy_generated_successfully",
                product=product.name,
                language=target_language,
                headline_length=len(headline),
                short_copy_length=len(short_copy),
            )

            return headline, short_copy

        except Exception as e:
            logger.error(
                "copy_generation_failed",
                product=product.name,
                language=target_language,
                error=str(e),
                exc_info=True,
            )
            raise

    async def validate_brand_compliance(
        self,
        image_bytes: bytes,
        copy_text: str,
        brand_guidelines: Optional[Dict] = None,
    ) -> Dict[str, any]:
        """
        Use GPT-4V to validate brand compliance
        """
        try:
            image_b64 = base64.b64encode(image_bytes).decode()

            compliance_prompt = self._create_brand_compliance_prompt(
                copy_text, brand_guidelines
            )

            response = await self.client.chat.completions.create(
                model="gpt-4-vision-preview",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": compliance_prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{image_b64}"
                                },
                            },
                        ],
                    }
                ],
                max_tokens=300,
            )

            compliance_result = self._parse_compliance_response(
                response.choices[0].message.content
            )

            logger.info(
                "brand_compliance_check_completed",
                score=compliance_result.get("score", 0),
            )

            return compliance_result

        except Exception as e:
            logger.error("brand_compliance_check_failed", error=str(e), exc_info=True)
            return {
                "score": 0.5,
                "status": "warning",
                "details": "Could not perform automated brand compliance check",
                "suggestions": ["Manual review recommended"],
            }

    def _create_image_prompt(
        self,
        product: ProductInfo,
        campaign_message: str,
        target_audience: TargetAudience,
        region: str,
        style_preferences: Optional[Dict] = None,
    ) -> str:
        """Create detailed DALL-E 3 prompt"""

        prompt_parts = [
            f"Professional product photography of {product.name}",
            f"Category: {product.category}",
            f"Setting: {region} market, targeting {target_audience.age_range} age group",
        ]

        if product.description:
            prompt_parts.append(f"Product details: {product.description}")

        prompt_parts.append(f"Campaign theme: {campaign_message}")

        if style_preferences:
            if "style" in style_preferences:
                prompt_parts.append(f"Style: {style_preferences['style']}")
            if "mood" in style_preferences:
                prompt_parts.append(f"Mood: {style_preferences['mood']}")
        else:
            prompt_parts.append("Style: modern, clean, professional, high-quality")

        prompt_parts.extend(
            [
                "High resolution, commercial photography quality",
                "Well-lit, sharp focus, attractive composition",
                "Suitable for social media marketing",
            ]
        )

        return ", ".join(prompt_parts)

    def _create_copy_prompt(
        self,
        base_message: str,
        product: ProductInfo,
        target_audience: TargetAudience,
        region: str,
        target_language: str,
    ) -> str:
        """Create GPT-4 prompt for copy generation"""

        prompt = f"""
Generate localized social media copy for this campaign:

Product: {product.name} ({product.category})
Base Message: {base_message}
Target Region: {region}
Target Language: {target_language}
Target Audience: {target_audience.age_range}, interests: {', '.join(target_audience.interests)}

Requirements:
1. Create 3 variations: Headline, Short Copy (1-2 sentences), Long Copy (3-4 sentences)
2. Adapt to local culture and preferences for {region}
3. Use {target_language} language
4. Keep brand message consistent while making it locally relevant
5. Include appropriate call-to-action
6. Format as JSON with keys: "headline", "short_copy", "long_copy"

Focus on engagement, cultural relevance, and conversion optimization.
        """.strip()

        return prompt

    def _create_brand_compliance_prompt(
        self, copy_text: str, brand_guidelines: Optional[Dict] = None
    ) -> str:
        """Create prompt for brand compliance checking"""

        prompt = f"""
Analyze this creative asset for brand compliance:

Copy Text: "{copy_text}"

Check for:
1. Brand consistency and voice
2. Legal compliance (avoid prohibited claims)
3. Professional quality
4. Appropriate messaging

Brand Guidelines: {brand_guidelines or 'Standard professional guidelines'}

Prohibited terms: {', '.join(settings.prohibited_words)}

Provide assessment as JSON with:
- "score": 0.0 to 1.0 (compliance score)
- "status": "passed", "warning", or "failed"
- "details": Brief explanation
- "suggestions": Array of improvement suggestions
        """.strip()

        return prompt

    def _parse_copy_response(
        self, response_text: str, language: str = "en"
    ) -> Dict[str, str]:
        """Parse response with better handling for non-English content"""
        if not response_text:
            return {"headline": "", "short_copy": ""}

        # Clean the response text
        cleaned_response = response_text.strip()

        # Try JSON parsing first
        try:
            import json

            # Handle cases where response might be wrapped in code blocks
            if cleaned_response.startswith("```json"):
                cleaned_response = (
                    cleaned_response.replace("```json", "").replace("```", "").strip()
                )
            elif cleaned_response.startswith("```"):
                cleaned_response = cleaned_response.replace("```", "").strip()

            parsed = json.loads(cleaned_response)
            if isinstance(parsed, dict):
                return {
                    "headline": parsed.get("headline", ""),
                    "short_copy": parsed.get("short_copy", ""),
                }
        except json.JSONDecodeError:
            pass

        # Fallback to regex/string parsing
        return self._fallback_parse_response(cleaned_response)

    def _fallback_parse_response(self, response_text: str) -> Tuple[str, str]:
        """Fallback parsing method for when JSON parsing fails"""
        import re

        # Try to extract headline and short_copy using various patterns
        patterns = [
            # JSON-like patterns
            r'"headline":\s*"([^"]+)"',
            r"'headline':\s*'([^']+)'",
            # Key-value patterns
            r"headline:\s*(.+?)(?:\n|short_copy:|$)",
            r"Headline:\s*(.+?)(?:\n|Short|$)",
            # Line-based patterns
            r"^(.+?)$",  # First line as headline
        ]

        headline = ""
        short_copy = ""

        for pattern in patterns:
            match = re.search(pattern, response_text, re.MULTILINE | re.IGNORECASE)
            if match and len(match.group(1).strip()) > 1:
                headline = match.group(1).strip()
                break

        # Similar patterns for short_copy
        copy_patterns = [
            r'"short_copy":\s*"([^"]+)"',
            r"'short_copy':\s*'([^']+)'",
            r"short_copy:\s*(.+?)(?:\n|$)",
            r"Short.*?:\s*(.+?)(?:\n|$)",
        ]

        for pattern in copy_patterns:
            match = re.search(pattern, response_text, re.MULTILINE | re.IGNORECASE)
            if match:
                short_copy = match.group(1).strip()
                break

        return headline, short_copy

    def _parse_compliance_response(self, response_text: str) -> Dict[str, any]:
        """Parse brand compliance response"""
        try:
            import json

            return json.loads(response_text)
        except:
            score = 0.7
            if "failed" in response_text.lower():
                score = 0.3
            elif "passed" in response_text.lower():
                score = 0.9

            return {
                "score": score,
                "status": "warning",
                "details": response_text[:200],
                "suggestions": ["Review response manually"],
            }
