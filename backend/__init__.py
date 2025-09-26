# # app/__init__.py
# """Creative Automation Pipeline - AI-powered social media campaign generation"""

# __version__ = "1.0.0"
# __author__ = "Creative Automation Team"

# # app/models/__init__.py
# """Data models for the Creative Automation Pipeline"""

# from .app.models.campaign import (
#     CampaignBrief,
#     CampaignRequest,
#     CampaignResult,
#     CampaignStatus,
#     ProductInfo,
#     TargetAudience,
#     AspectRatio,
#     AssetInfo,
#     ComplianceCheck,
#     GenerationResult,
#     HealthCheck
# )

# __all__ = [
#     "CampaignBrief",
#     "CampaignRequest",
#     "CampaignResult",
#     "CampaignStatus",
#     "ProductInfo",
#     "TargetAudience",
#     "AspectRatio",
#     "AssetInfo",
#     "ComplianceCheck",
#     "GenerationResult",
#     "HealthCheck"
# ]

# # app/services/__init__.py
# """Services for the Creative Automation Pipeline"""

# from .app.services.genai_service import GenAIService
# from .app.services.storage_service import StorageService
# from .app.services.image_service import ImageService
# from .app.services.compliance_service import ComplianceService
# from .app.services.agent_service import AgentService

# __all__ = [
#     "GenAIService",
#     "StorageService",
#     "ImageService",
#     "ComplianceService",
#     "AgentService"
# ]

# # app/api/__init__.py
# """API routes and middleware"""

# # app/api/routes/__init__.py
# """API route modules"""

# from . import campaigns, assets, health

# __all__ = ["campaigns", "assets", "health"]

# # app/utils/__init__.py
# """Utility functions and helpers"""

# from .app.utils.logger import setup_logging

# __all__ = ["setup_logging"]
