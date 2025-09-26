from pydantic_settings import BaseSettings
from pydantic import Field, validator
from typing import Optional, List


class Settings(BaseSettings):
    # API Configuration
    app_name: str = "Creative Automation Pipeline"
    version: str = "1.0.0"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    openai_api_key: str = ""
    openai_model_gpt: str = "gpt-4"
    openai_model_dalle: str = "dall-e-3"

    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    s3_bucket_input: str = "creative-pipeline-input"
    s3_bucket_output: str = "creative-pipeline-output"

    database_url: Optional[str] = None
    database_username: str = ""
    database_password: str = ""
    database_hostname: str = ""
    database_port: int = 5432
    database_name: str = ""

    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    rate_limit_requests: int = 100
    rate_limit_window: int = 3600  # 1 hour in seconds

    max_image_size: int = 10 * 1024 * 1024  # 10MB
    supported_formats: List[str] = Field(default=["jpg", "jpeg", "png", "webp"])
    output_quality: int = 90

    brand_colors_str: str = Field(
        default="#FF6B6B,#4ECDC4,#45B7D1,#96CEB4,#FFEAA7", alias="BRAND_COLORS"
    )
    required_logo_presence: bool = True
    min_logo_size_ratio: float = 0.05  # 5% of image area

    prohibited_words_str: str = Field(
        default="guarantee,promise,miracle,instant,free money,risk-free,100% safe,no side effects",
        alias="PROHIBITED_WORDS",
    )

    aspect_ratios_str: str = Field(
        default="square:1:1,story:9:16,landscape:16:9,portrait:4:5",
        alias="ASPECT_RATIOS",
    )

    dalle_size: str = "1024x1024"
    dalle_quality: str = "standard"
    dalle_n: int = 1

    @validator("brand_colors_str", pre=True)
    def validate_brand_colors(cls, v):
        if isinstance(v, str):
            return v
        elif isinstance(v, list):
            return ",".join(v)
        return str(v)

    @validator("prohibited_words_str", pre=True)
    def validate_prohibited_words(cls, v):
        if isinstance(v, str):
            return v
        elif isinstance(v, list):
            return ",".join(v)
        return str(v)

    @property
    def brand_colors(self) -> List[str]:
        """Convert brand_colors_str to list"""
        if not self.brand_colors_str:
            return ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7"]
        return [color.strip() for color in self.brand_colors_str.split(",")]

    @property
    def prohibited_words(self) -> List[str]:
        """Convert prohibited_words_str to list"""
        if not self.prohibited_words_str:
            return [
                "guarantee",
                "promise",
                "miracle",
                "instant",
                "free money",
                "risk-free",
                "100% safe",
                "no side effects",
            ]
        return [word.strip().lower() for word in self.prohibited_words_str.split(",")]

    @property
    def aspect_ratios(self) -> dict:
        """Convert aspect_ratios_str to dict"""
        if not self.aspect_ratios_str:
            return {
                "square": (1, 1),
                "story": (9, 16),
                "landscape": (16, 9),
                "portrait": (4, 5),
            }

        ratios = {}
        for item in self.aspect_ratios_str.split(","):
            parts = item.strip().split(":")
            if len(parts) == 3:
                name, width, height = parts
                ratios[name] = (int(width), int(height))

        return (
            ratios
            if ratios
            else {
                "square": (1, 1),
                "story": (9, 16),
                "landscape": (16, 9),
                "portrait": (4, 5),
            }
        )

    class Config:
        env_file = ".env"
        case_sensitive = False
        # Allow field aliases
        populate_by_name = True


# Global settings instance
settings = Settings()
