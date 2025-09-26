import io
import structlog

from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from fastapi.responses import StreamingResponse

from app.services.storage_service import StorageService
from app.services.image_service import ImageService

logger = structlog.get_logger()
router = APIRouter()


def get_storage_service() -> StorageService:
    return StorageService()


def get_image_service() -> ImageService:
    return ImageService()


@router.post("/assets/upload")
async def upload_asset(
    campaign_id: str,
    file: UploadFile = File(...),
    storage_service: StorageService = Depends(get_storage_service),
):
    """
    Upload input asset for a campaign
    """
    try:
        if file.size > 10 * 1024 * 1024:  # 10MB limit
            raise HTTPException(
                status_code=413, detail="File size too large. Maximum 10MB allowed."
            )

        file_content = await file.read()

        s3_key = await storage_service.upload_input_asset(
            campaign_id=campaign_id,
            filename=file.filename,
            file_content=file_content,
            content_type=file.content_type,
        )

        logger.info(
            "asset_uploaded_successfully",
            campaign_id=campaign_id,
            filename=file.filename,
            s3_key=s3_key,
        )

        return {
            "message": "Asset uploaded successfully",
            "s3_key": s3_key,
            "filename": file.filename,
            "size": len(file_content),
        }

    except Exception as e:
        logger.error(
            "asset_upload_failed",
            campaign_id=campaign_id,
            filename=file.filename if file else "unknown",
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(status_code=500, detail=f"Asset upload failed: {str(e)}")


@router.get("/assets/{campaign_id}")
async def list_campaign_assets(
    campaign_id: str, storage_service: StorageService = Depends(get_storage_service)
):
    """
    List all assets for a campaign
    """
    try:
        assets = await storage_service.find_existing_assets(campaign_id)

        return {
            "campaign_id": campaign_id,
            "asset_count": len(assets),
            "assets": assets,
        }

    except Exception as e:
        logger.error(
            "asset_listing_failed", campaign_id=campaign_id, error=str(e), exc_info=True
        )
        raise HTTPException(status_code=500, detail="Failed to list campaign assets")


@router.get("/assets/{campaign_id}/download/{s3_key:path}")
async def download_asset(
    campaign_id: str,
    s3_key: str,
    storage_service: StorageService = Depends(get_storage_service),
):
    """
    Download an asset from S3
    """
    try:
        if campaign_id not in s3_key:
            raise HTTPException(status_code=403, detail="Access denied to this asset")
        asset_content = await storage_service.download_asset(s3_key)

        content_type = "application/octet-stream"
        if s3_key.lower().endswith((".jpg", ".jpeg")):
            content_type = "image/jpeg"
        elif s3_key.lower().endswith(".png"):
            content_type = "image/png"
        elif s3_key.lower().endswith(".webp"):
            content_type = "image/webp"

        return StreamingResponse(
            io.BytesIO(asset_content),
            media_type=content_type,
            headers={
                "Content-Disposition": f"attachment; filename={s3_key.split('/')[-1]}"
            },
        )

    except Exception as e:
        logger.error(
            "asset_download_failed",
            campaign_id=campaign_id,
            s3_key=s3_key,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(status_code=500, detail="Failed to download asset")


@router.get("/assets/{campaign_id}/presigned-url/{s3_key:path}")
async def get_presigned_url(
    campaign_id: str,
    s3_key: str,
    expiration: int = 3600,
    storage_service: StorageService = Depends(get_storage_service),
):
    """
    Get presigned URL for asset access
    """
    try:
        if campaign_id not in s3_key:
            raise HTTPException(status_code=403, detail="Access denied to this asset")

        url = await storage_service.generate_presigned_url(
            s3_key=s3_key, expiration=expiration
        )

        return {"presigned_url": url, "expires_in": expiration, "s3_key": s3_key}

    except Exception as e:
        logger.error(
            "presigned_url_generation_failed",
            campaign_id=campaign_id,
            s3_key=s3_key,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(status_code=500, detail="Failed to generate presigned URL")


@router.get("/storage/stats")
async def get_storage_stats(
    storage_service: StorageService = Depends(get_storage_service),
):
    """
    Get storage usage statistics
    """
    try:
        stats = await storage_service.get_storage_stats()
        return stats

    except Exception as e:
        logger.error("storage_stats_failed", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get storage statistics")
