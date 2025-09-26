from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class APIResponse(BaseModel):
    """Base API response model"""

    success: bool = True
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ErrorResponse(APIResponse):
    """Error response model"""

    success: bool = False
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class CampaignCreationResponse(APIResponse):
    """Response for campaign creation"""

    campaign_id: str
    status: str


class AssetUploadResponse(APIResponse):
    """Response for asset upload"""

    s3_key: str
    filename: str
    size: int


class HealthCheckResponse(BaseModel):
    """Health check response"""

    status: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str
    services: Dict[str, str] = Field(default_factory=dict)
    uptime: Optional[float] = None


class DetailedHealthCheckResponse(BaseModel):
    """Detailed health check response"""

    timestamp: datetime = Field(default_factory=datetime.utcnow)
    services: Dict[str, Any] = Field(default_factory=dict)
    performance: Dict[str, Any] = Field(default_factory=dict)
    configuration: Dict[str, Any] = Field(default_factory=dict)


class MonitoringDashboardResponse(BaseModel):
    """Monitoring dashboard response"""

    timestamp: datetime = Field(default_factory=datetime.utcnow)
    overview: Dict[str, Any] = Field(default_factory=dict)
    alerts: List[Dict[str, Any]] = Field(default_factory=list)
    performance: Dict[str, Any] = Field(default_factory=dict)


class StorageStatsResponse(BaseModel):
    """Storage statistics response"""

    input_bucket: str
    output_bucket: str
    buckets: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    total_objects: int = 0
    total_size_bytes: int = 0


class AssetListResponse(BaseModel):
    """Response for listing campaign assets"""

    campaign_id: str
    asset_count: int
    assets: List[Dict[str, Any]] = Field(default_factory=list)


class CampaignListResponse(BaseModel):
    """Response for listing campaigns"""

    campaigns: List[Dict[str, Any]]
    total_count: int
    page: int = 1
    page_size: int = 10


class PresignedUrlResponse(BaseModel):
    """Response for presigned URL generation"""

    presigned_url: str
    expires_in: int
    s3_key: str


class ValidationErrorResponse(BaseModel):
    """Response for validation errors"""

    error: str = "Validation Error"
    details: List[Dict[str, Any]] = Field(default_factory=list)

    class Config:
        schema_extra = {
            "example": {
                "error": "Validation Error",
                "details": [
                    {
                        "loc": ["body", "products"],
                        "msg": "At least 2 products are required",
                        "type": "value_error",
                    }
                ],
            }
        }


class ServiceStatusResponse(BaseModel):
    """Response for individual service status"""

    service_name: str
    status: str
    response_time: Optional[float] = None
    last_check: datetime = Field(default_factory=datetime.utcnow)
    details: Optional[Dict[str, Any]] = None


class ComplianceReportResponse(BaseModel):
    """Response for compliance check reports"""

    campaign_id: str
    overall_score: float
    check_results: List[Dict[str, Any]] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    passed_checks: int = 0
    failed_checks: int = 0
    warning_checks: int = 0


class GenerationProgressResponse(BaseModel):
    """Response for generation progress tracking"""

    campaign_id: str
    status: str
    progress_percentage: float = 0.0
    current_step: str
    estimated_completion: Optional[datetime] = None
    assets_completed: int = 0
    assets_total: int = 0


class BatchOperationResponse(BaseModel):
    """Response for batch operations"""

    operation_id: str
    total_items: int
    successful_items: int
    failed_items: int
    errors: List[Dict[str, Any]] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class SystemMetricsResponse(BaseModel):
    """Response for system performance metrics"""

    timestamp: datetime = Field(default_factory=datetime.utcnow)
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    disk_usage: float = 0.0
    active_requests: int = 0
    total_requests_today: int = 0
    average_response_time: float = 0.0


class AlertResponse(BaseModel):
    """Response for system alerts"""

    alert_id: str
    alert_type: str
    title: str
    message: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    resolved: bool = False
    metadata: Optional[Dict[str, Any]] = None
