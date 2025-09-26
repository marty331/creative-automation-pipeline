import uuid
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime
from pydantic import validator
from sqlmodel import Field, SQLModel
from sqlalchemy import Column, JSON


class CampaignStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AspectRatio(str, Enum):
    SQUARE = "square"  # 1:1
    STORY = "story"  # 9:16
    LANDSCAPE = "landscape"  # 16:9
    PORTRAIT = "portrait"  # 4:5


class ProductInfo(SQLModel, table=True):
    """Details about a single product"""

    __tablename__ = "product_info"
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(..., description="Product name")
    category: str = Field(..., description="Product category")
    description: Optional[str] = Field(None, description="Product description")
    price: Optional[float] = Field(None, description="Product price")
    currency: Optional[str] = Field("USD", description="Currency code")


class TargetAudience(SQLModel, table=True):
    """Details about the target audience"""

    __tablename__ = "target_audiences"
    id: Optional[int] = Field(default=None, primary_key=True)
    age_range: str = Field(..., description="Age range (e.g., '25-35')")
    gender: Optional[str] = Field(None, description="Target gender")
    interests: List[str] = Field(sa_column=Column(JSON))
    location: Optional[str] = Field(None, description="Geographic location")


class CampaignBrief(SQLModel, table=True):
    """Brief for creating a new campaign"""

    __tablename__ = "campaign_briefs"
    id: Optional[int] = Field(default=None, primary_key=True)
    campaign_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    products: List[ProductInfo] = Field(
        ...,
        min_items=2,
        description="At least 2 products required",
        sa_column=Column(JSON),
    )
    target_region: str = Field(..., description="Target market/region")
    target_audience: TargetAudience = Field(
        ..., description="Target audience details", sa_column=Column(JSON)
    )
    campaign_message: str = Field(
        ..., min_length=10, description="Main campaign message"
    )
    brand_guidelines: Optional[Dict[str, Any]] = Field(
        None, description="Brand-specific guidelines", sa_column=Column(JSON)
    )
    aspect_ratios: List[AspectRatio] = Field(
        default=[AspectRatio.SQUARE, AspectRatio.STORY, AspectRatio.LANDSCAPE],
        description="Required aspect ratios",
        sa_column=Column(JSON),
    )
    language: str = Field(default="en", description="Primary language code")
    additional_languages: List[str] = Field(
        default_factory=list,
        description="Additional localization languages",
        sa_column=Column(JSON),
    )
    deadline: Optional[datetime] = Field(None, description="Campaign deadline")

    @validator("products")
    def validate_products(cls, v):
        if len(v) < 2:
            raise ValueError("At least 2 products are required")
        return v

    @validator("aspect_ratios")
    def validate_aspect_ratios(cls, v):
        if len(v) < 3:
            raise ValueError("At least 3 aspect ratios are required")
        return v


class AssetInfo(SQLModel, table=True):
    """Metadata for a single asset"""

    __tablename__ = "asset_info"
    id: Optional[int] = Field(default=None, primary_key=True)
    asset_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    file_path: str
    file_size: int
    content_type: str
    product_name: Optional[str] = None
    aspect_ratio: Optional[AspectRatio] = None
    is_generated: bool = False
    generation_prompt: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ComplianceCheck(SQLModel, table=True):
    """Result of a single compliance check"""

    __tablename__ = "compliance_checks"
    id: Optional[int] = Field(default=None, primary_key=True)
    check_type: str
    status: str
    score: float
    details: str
    suggestions: List[str] = Field(default_factory=list, sa_column=Column(JSON))


class GenerationResult(SQLModel, table=True):
    """Result of generating a single asset"""

    __tablename__ = "generation_results"
    id: Optional[int] = Field(default=None, primary_key=True)
    asset: AssetInfo = Field(sa_column=Column(JSON))
    compliance_checks: List[ComplianceCheck] = Field(
        default_factory=list, sa_column=Column(JSON)
    )
    generation_time: float
    cost_estimate: Optional[float] = None


class CampaignResult(SQLModel, table=True):
    """Result model for a completed campaign"""

    __tablename__ = "campaign_results"
    campaign_id: str = Field(default=None, primary_key=True)
    status: CampaignStatus
    brief: CampaignBrief = Field(sa_column=Column(JSON))
    generated_assets: List[GenerationResult] = Field(
        default_factory=list, sa_column=Column(JSON)
    )
    total_processing_time: float
    total_cost_estimate: float
    compliance_summary: Dict[str, Any] = Field(
        default_factory=dict, sa_column=Column(JSON)
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


class CampaignRequest(SQLModel, table=True):
    """Request model for creating a new campaign"""

    __tablename__ = "campaign_requests"
    id: Optional[int] = Field(default=None, primary_key=True)
    brief: CampaignBrief = Field(sa_column=Column(JSON))
    existing_assets: List[str] = Field(
        default_factory=list,
        description="Paths to existing assets",
        sa_column=Column(JSON),
    )
    generate_missing: bool = Field(True, description="Generate missing assets using AI")
    force_regenerate: bool = Field(
        False, description="Regenerate all assets even if they exist"
    )
    frontend_campaign_id: Optional[str] = None

    @property
    def brief_obj(self) -> CampaignBrief:
        """Get brief as a proper CampaignBrief object"""
        if isinstance(self.brief, dict):
            return CampaignBrief(**self.brief)
        return self.brief


class HealthCheck(SQLModel, table=True):
    """Health check response model"""

    __tablename__ = "health_checks"
    id: Optional[int] = Field(default=None, primary_key=True)
    status: str = "healthy"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str
    services: Dict[str, str] = Field(default_factory=dict, sa_column=Column(JSON))
