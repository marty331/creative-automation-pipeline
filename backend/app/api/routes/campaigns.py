import time
import datetime
import uuid
from typing import List, Dict

import structlog

import numpy as np
from decimal import Decimal


from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends

from sqlalchemy.orm import Session

from app.models.campaign import (
    AspectRatio,
    CampaignBrief,
    CampaignRequest,
    CampaignResult,
    CampaignStatus,
    GenerationResult,
    ProductInfo,
    TargetAudience,
    AssetInfo,
)
from app.services.genai_service import GenAIService
from app.services.storage_service import StorageService
from app.services.image_service import ImageService
from app.services.compliance_service import ComplianceService
from app.services.agent_service import AgentService

from database import get_db, engine


logger = structlog.get_logger()
router = APIRouter()


# Service dependencies
def get_genai_service() -> GenAIService:
    return GenAIService()


def get_storage_service() -> StorageService:
    return StorageService()


def get_image_service() -> ImageService:
    return ImageService()


def get_compliance_service() -> ComplianceService:
    return ComplianceService()


def get_agent_service() -> AgentService:
    return AgentService()


@router.post("/campaigns", response_model=Dict[str, str])
async def create_campaign(
    campaign_request: CampaignRequest,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_db),
    genai_service: GenAIService = Depends(get_genai_service),
    storage_service: StorageService = Depends(get_storage_service),
    image_service: ImageService = Depends(get_image_service),
    compliance_service: ComplianceService = Depends(get_compliance_service),
    agent_service: AgentService = Depends(get_agent_service),
):
    """
    Create a new campaign and start processing
    """
    logger.info(f"Received campaign request: {campaign_request}")
    try:
        logger.info(f"products in brief: {campaign_request.brief_obj.products}")
        if len(campaign_request.brief_obj.products) < 2:
            raise HTTPException(
                status_code=400,
                detail="At least two products are required in the campaign brief.",
            )
        if len(campaign_request.brief_obj.aspect_ratios) < 1:
            raise HTTPException(
                status_code=400,
                detail="At least one aspect ratio must be specified.",
            )
        campaign_id = campaign_request.frontend_campaign_id or str(uuid.uuid4())
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))

    if isinstance(campaign_request.brief, dict):
        brief = CampaignBrief(**campaign_request.brief)
    else:
        brief = campaign_request.brief
    brief.campaign_id = campaign_id

    logger.info(
        "campaign_creation_started",
        campaign_id=campaign_id,
        products_count=len(campaign_request.brief_obj.products),
        aspect_ratios_count=len(campaign_request.brief_obj.aspect_ratios),
    )
    logger.info(f"Using campaign_id: {campaign_id}")
    logger.info(f"Existing assets: {campaign_request.existing_assets}")

    try:
        campaign_result = CampaignResult(
            campaign_id=brief.campaign_id,
            brief=brief.model_dump(),
            status=CampaignStatus.PENDING,
            generated_assets=[],
            total_processing_time=0.0,
            total_cost_estimate=0.0,
            compliance_summary={},
            created_at=datetime.datetime.utcnow(),
            completed_at=datetime.datetime.utcnow(),
            error_message=None,
        )
        session.add(campaign_result)
        session.commit()
        session.refresh(campaign_result)
    except Exception as e:
        logger.error(
            "campaign_initialization_failed",
            campaign_id=campaign_id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(status_code=500, detail="Failed to initialize campaign.")

    # Create assets for the campaign in the background
    try:
        logger.info("starting_background_task", campaign_id=campaign_id)
        background_tasks.add_task(
            process_campaign,
            campaign_id,
            campaign_request,
            genai_service,
            storage_service,
            image_service,
            compliance_service,
            agent_service,
        )
    except Exception as e:
        logger.error(
            "background_task_start_failed",
            campaign_id=campaign_id,
            error=str(e),
            exc_info=True,
        )
        campaign = (
            session.query(CampaignResult)
            .filter(CampaignResult.campaign_id == campaign_id)
            .first()
        )
        if campaign:
            campaign.status = CampaignStatus.FAILED
            campaign.error_message = "Failed to start background task."
            session.add(campaign)
            session.commit()
            session.refresh(campaign)
        raise HTTPException(
            status_code=500, detail="Failed to start campaign processing."
        )

    return {
        "campaign_id": campaign_id,
        "status": "processing_started",
        "message": "Campaign processing initiated. Use GET /campaigns/{campaign_id} to check status.",
    }


@router.get("/campaigns/{campaign_id}", response_model=CampaignResult)
async def get_campaign_status(campaign_id: str, session: Session = Depends(get_db)):
    """
    Get campaign processing status and results
    """
    found_campaign = (
        session.query(CampaignResult)
        .filter(CampaignResult.campaign_id == campaign_id)
        .order_by(CampaignResult.created_at.desc())
        .first()
    )
    if not found_campaign:
        raise HTTPException(status_code=404, detail=f"Campaign {campaign_id} not found")

    return found_campaign


@router.get("/campaigns", response_model=List[CampaignResult])
async def list_campaigns(
    limit: int = 10, offset: int = 0, session: Session = Depends(get_db)
):
    """
    List all campaigns with pagination
    """
    campaigns = session.query(CampaignResult).offset(offset).limit(limit).all()
    return campaigns[offset: offset + limit]


@router.delete("/campaigns/{campaign_id}")
async def delete_campaign(campaign_id: str, session: Session = Depends(get_db)):
    """
    Delete a campaign and its associated assets
    """
    campaigns = (
        session.query(CampaignResult)
        .filter(CampaignResult.campaign_id == campaign_id)
        .all()
    )
    if not campaigns:
        raise HTTPException(status_code=404, detail=f"Campaign {campaign_id} not found")

    # TODO: Also delete assets from S3
    for campaign in campaigns:
        session.delete(campaign)
        session.commit()

    return {"message": f"Campaign {campaign_id} deleted successfully"}


async def process_campaign(
    campaign_id: str,
    campaign_request: CampaignRequest,
    genai_service: GenAIService,
    storage_service: StorageService,
    image_service: ImageService,
    compliance_service: ComplianceService,
    agent_service: AgentService,
):
    """
    Background task to process campaign and generate assets
    """
    logger.info(
        "campaign_processing_started",
        campaign_id=campaign_id,
        campaign_request=campaign_request,
        products=campaign_request.brief_obj.products,
    )

    def serialize_for_db(obj):
        """Helper to serialize objects for database storage"""
        if obj is None:
            return None
        elif isinstance(obj, datetime.datetime):
            return obj.isoformat()
        elif isinstance(obj, datetime.date):
            return obj.isoformat()
        elif isinstance(obj, datetime.time):
            return obj.isoformat()
        elif isinstance(obj, Decimal):
            return float(obj)
        elif hasattr(obj, "item") and callable(obj.item):  # numpy scalar
            return obj.item()
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, list):
            return [serialize_for_db(item) for item in obj]
        elif isinstance(obj, tuple):
            return [serialize_for_db(item) for item in obj]
        elif hasattr(obj, "model_dump"):
            # Recursively serialize the dumped data
            return serialize_for_db(obj.model_dump())
        elif hasattr(obj, "dict"):
            # Recursively serialize the dict data
            return serialize_for_db(obj.dict())
        elif isinstance(obj, dict):
            return {k: serialize_for_db(v) for k, v in obj.items()}
        elif isinstance(obj, (str, int, float, bool)):
            return obj
        else:
            # Fallback: convert to string
            return str(obj)

    with Session(engine) as session:
        if isinstance(campaign_request.brief, dict):
            brief = CampaignBrief(**campaign_request.brief)
        else:
            brief = campaign_request.brief
        target_audience = TargetAudience(**brief.target_audience)
        start_time = time.time()
        generation_results = []
        campaign_result = CampaignResult(
            campaign_id=campaign_id,
            status=CampaignStatus.PROCESSING,
            brief=serialize_for_db(brief),
            generated_assets=[],
            total_processing_time=0.0,
            total_cost_estimate=0.0,
            compliance_summary={},
            created_at=datetime.datetime.utcnow(),
            completed_at=None,
            error_message=None,
        )
        campaign_result = session.merge(campaign_result)
        session.commit()
        session.refresh(campaign_result)
        try:

            await agent_service.notify_campaign_started(
                campaign_id, campaign_request.brief
            )

            generated_assets = []
            total_cost = 0.0

            for product in campaign_request.brief_obj.products:
                product = (
                    ProductInfo(**product) if isinstance(product, dict) else product
                )
                logger.info(
                    "processing_product",
                    campaign_id=campaign_id,
                    product=product,
                    campaign_request=campaign_request,
                    target_audience=target_audience,
                )

                existing_assets = await storage_service.find_existing_assets(
                    campaign_id, product.name
                )
                logger.info(
                    f"Existing assets for product {product.name}: {existing_assets}"
                )

                if not existing_assets or campaign_request.force_regenerate:
                    try:
                        image_bytes, generation_prompt = (
                            await genai_service.generate_image(
                                product=product,
                                campaign_message=campaign_request.brief_obj.campaign_message,
                                target_audience=target_audience,
                                region=campaign_request.brief_obj.target_region,
                            )
                        )

                        headline, short_copy = (
                            await genai_service.generate_localized_copy(
                                base_message=campaign_request.brief_obj.campaign_message,
                                product=product,
                                target_audience=target_audience,
                                region=campaign_request.brief_obj.target_region,
                                target_language=campaign_request.brief_obj.language,
                            )
                        )

                        # Create variants for each aspect ratio
                        for aspect_ratio in campaign_request.brief_obj.aspect_ratios:
                            aspect_ratio = (
                                AspectRatio(**aspect_ratio)
                                if isinstance(aspect_ratio, dict)
                                else aspect_ratio
                            )
                            resized_image = await image_service.resize_to_aspect_ratio(
                                image_bytes, aspect_ratio
                            )

                            final_image = await image_service.add_text_overlay(
                                resized_image,
                                headline if len(headline) > 1 else short_copy,
                                aspect_ratio,
                            )

                            asset_path = await storage_service.upload_generated_asset(
                                campaign_id=campaign_id,
                                product_name=product.name,
                                aspect_ratio=aspect_ratio,
                                image_bytes=final_image,
                            )

                            asset_info = AssetInfo(
                                filename=asset_path.split("/")[-1],
                                file_path=asset_path,
                                file_size=len(final_image),
                                content_type="image/jpeg",
                                product_name=product.name,
                                aspect_ratio=aspect_ratio,
                                is_generated=True,
                                generation_prompt=generation_prompt,
                            )

                            compliance_checks = []

                            brand_check = (
                                await compliance_service.check_brand_compliance(
                                    final_image,
                                    headline,
                                    brief.brand_guidelines,
                                )
                            )
                            compliance_checks.append(brand_check)

                            legal_check = (
                                await compliance_service.check_legal_compliance(
                                    headline
                                )
                            )
                            compliance_checks.append(legal_check)

                            quality_check = (
                                await compliance_service.check_image_quality(
                                    final_image
                                )
                            )
                            compliance_checks.append(quality_check)

                            generation_cost = (
                                0.04  # Approximate DALL-E 3 cost per image
                            )
                            total_cost += generation_cost

                            generation_result = GenerationResult(
                                asset=asset_info,
                                compliance_checks=compliance_checks,
                                generation_time=time.time() - start_time,
                                cost_estimate=generation_cost,
                            )

                            generated_assets.append(generation_result)
                            generation_results.append(generation_result)

                            logger.info(
                                "asset_generated",
                                campaign_id=campaign_id,
                                product=product.name,
                                aspect_ratio=aspect_ratio,
                                compliance_score=sum(c.score for c in compliance_checks) / len(compliance_checks),
                            )

                    except Exception as e:
                        logger.error(
                            "asset_generation_failed",
                            campaign_id=campaign_id,
                            product=product.name,
                            error=str(e),
                            exc_info=True,
                        )
                        continue
                else:
                    logger.info(
                        "using_existing_assets",
                        campaign_id=campaign_id,
                        product=product.name,
                        existing_count=len(existing_assets),
                    )
                    for asset in existing_assets:

                        # Download from S3
                        image_bytes = await storage_service.download_asset(
                            asset["s3_key"], from_output=False
                        )
                        generation_prompt = "N/A - existing asset"

                        headline, short_copy = (
                            await genai_service.generate_localized_copy(
                                base_message=campaign_request.brief_obj.campaign_message,
                                product=product,
                                target_audience=target_audience,
                                region=campaign_request.brief_obj.target_region,
                                target_language=campaign_request.brief_obj.language,
                                from_existing=True,
                            )
                        )

                        # Create variants for each aspect ratio
                        for aspect_ratio in campaign_request.brief_obj.aspect_ratios:
                            aspect_ratio = (
                                AspectRatio(**aspect_ratio)
                                if isinstance(aspect_ratio, dict)
                                else aspect_ratio
                            )
                            resized_image = await image_service.resize_to_aspect_ratio(
                                image_bytes, aspect_ratio
                            )

                            final_image = await image_service.add_text_overlay(
                                resized_image,
                                headline if len(headline) > 1 else short_copy,
                                aspect_ratio,
                            )

                            asset_path = await storage_service.upload_generated_asset(
                                campaign_id=campaign_id,
                                product_name=product.name,
                                aspect_ratio=aspect_ratio,
                                image_bytes=final_image,
                            )

                            asset_info = AssetInfo(
                                filename=asset_path.split("/")[-1],
                                file_path=asset_path,
                                file_size=len(final_image),
                                content_type="image/jpeg",
                                product_name=product.name,
                                aspect_ratio=aspect_ratio,
                                is_generated=True,
                                generation_prompt=generation_prompt,
                            )

                            compliance_checks = []

                            brand_check = (
                                await compliance_service.check_brand_compliance(
                                    final_image,
                                    headline,
                                    brief.brand_guidelines,
                                )
                            )
                            compliance_checks.append(brand_check)

                            legal_check = (
                                await compliance_service.check_legal_compliance(
                                    headline
                                )
                            )
                            compliance_checks.append(legal_check)

                            quality_check = (
                                await compliance_service.check_image_quality(
                                    final_image
                                )
                            )
                            compliance_checks.append(quality_check)

                            generation_cost = (
                                0.04  # Approximate DALL-E 3 cost per image
                            )
                            total_cost += generation_cost

                            generation_result = GenerationResult(
                                asset=asset_info,
                                compliance_checks=compliance_checks,
                                generation_time=time.time() - start_time,
                                cost_estimate=generation_cost,
                            )

                            generated_assets.append(generation_result)
                            generation_results.append(generation_result)

                            logger.info(
                                "asset_generated",
                                campaign_id=campaign_id,
                                product=product.name,
                                aspect_ratio=aspect_ratio,
                                compliance_score=sum(c.score for c in compliance_checks) / len(compliance_checks),
                            )

            total_processing_time = time.time() - start_time

            compliance_summary = compile_compliance_summary(generated_assets)

            campaign_result.generated_assets = serialize_for_db(generation_results)
            campaign_result.compliance_summary = serialize_for_db(compliance_summary)
            campaign_result.status = CampaignStatus.COMPLETED
            campaign_result.completed_at = datetime.datetime.utcnow()
            campaign_result.total_processing_time = total_processing_time
            campaign_result.total_cost_estimate = total_cost
            campaign_result.brief = serialize_for_db(brief)
            campaign_result.campaign_id = campaign_id

            session.commit()
            session.refresh(campaign_result)

            logger.info(f"Final campaign result: {campaign_result}")

            await agent_service.notify_campaign_completed(
                campaign_result, compliance_summary
            )

            logger.info(
                "campaign_processing_completed",
                campaign_id=campaign_id,
                assets_generated=len(generated_assets),
                total_time=total_processing_time,
                total_cost=total_cost,
            )

        except Exception as e:
            logger.error(
                "campaign_processing_failed",
                campaign_id=campaign_id,
                error=str(e),
                exc_info=True,
            )

            campaign_result.status = CampaignStatus.FAILED
            campaign_result.completed_at = datetime.datetime.utcnow()
            campaign_result.error_message = str(e)
            session.commit()
            session.refresh(campaign_result)

            await agent_service.notify_campaign_failed(campaign_id, str(e))


def compile_compliance_summary(
    generated_assets: List[GenerationResult],
) -> Dict[str, any]:
    """
    Compile overall compliance summary from all generated assets
    """
    if not generated_assets:
        return {}

    all_checks = []
    for asset in generated_assets:
        all_checks.extend(asset.compliance_checks)

    if not all_checks:
        return {}

    check_types = {}
    for check in all_checks:
        if check.check_type not in check_types:
            check_types[check.check_type] = []
        check_types[check.check_type].append(check.score)

    summary = {
        "total_assets": len(generated_assets),
        "total_checks": len(all_checks),
        "average_scores": {
            check_type: sum(scores) / len(scores)
            for check_type, scores in check_types.items()
        },
    }

    overall_score = sum(check.score for check in all_checks) / len(all_checks)
    if overall_score >= 0.8:
        summary["overall_status"] = "passed"
    elif overall_score >= 0.6:
        summary["overall_status"] = "warning"
    else:
        summary["overall_status"] = "failed"

    summary["overall_score"] = overall_score

    return summary
