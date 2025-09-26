import boto3
import structlog
from typing import List, Dict, Optional, Any
import json
from datetime import datetime
from botocore.exceptions import ClientError, NoCredentialsError

from app.config import settings
from app.models.campaign import AspectRatio

logger = structlog.get_logger()


class StorageService:
    """Service for AWS S3 storage operations"""

    def __init__(self):
        try:
            self.s3_client = boto3.client(
                "s3",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region,
            )
            self.input_bucket = settings.s3_bucket_input
            self.output_bucket = settings.s3_bucket_output

            self._ensure_buckets_exist()

        except NoCredentialsError:
            logger.error("aws_credentials_not_found")
            raise
        except Exception as e:
            logger.error("s3_initialization_failed", error=str(e))
            raise

    def _ensure_buckets_exist(self):
        """Create S3 buckets if they don't exist"""
        buckets = [self.input_bucket, self.output_bucket]

        for bucket in buckets:
            try:
                self.s3_client.head_bucket(Bucket=bucket)
                logger.info("bucket_exists", bucket=bucket)
            except ClientError as e:
                error_code = e.response["Error"]["Code"]
                if error_code == "404":
                    try:
                        self.s3_client.create_bucket(
                            Bucket=bucket,
                            CreateBucketConfiguration=(
                                {"LocationConstraint": settings.aws_region}
                                if settings.aws_region != "us-east-1"
                                else {}
                            ),
                        )
                        logger.info("bucket_created", bucket=bucket)
                    except Exception as create_error:
                        logger.error(
                            "bucket_creation_failed",
                            bucket=bucket,
                            error=str(create_error),
                        )
                        raise
                else:
                    logger.error("bucket_access_error", bucket=bucket, error=str(e))
                    raise

    async def upload_input_asset(
        self,
        campaign_id: str,
        filename: str,
        file_content: bytes,
        content_type: str = "application/octet-stream",
        metadata: Optional[Dict[str, str]] = None,
    ) -> str:
        """
        Upload input asset to S3

        Returns:
            S3 key path
        """
        try:
            s3_key = f"input/{campaign_id}/{filename}"

            upload_metadata = {
                "campaign-id": campaign_id,
                "upload-timestamp": datetime.utcnow().isoformat(),
                "content-type": content_type,
            }

            if metadata:
                upload_metadata.update(metadata)

            self.s3_client.put_object(
                Bucket=self.input_bucket,
                Key=s3_key,
                Body=file_content,
                ContentType=content_type,
                Metadata=upload_metadata,
            )

            logger.info(
                "input_asset_uploaded",
                campaign_id=campaign_id,
                filename=filename,
                s3_key=s3_key,
                size=len(file_content),
            )

            return s3_key

        except Exception as e:
            logger.error(
                "input_asset_upload_failed",
                campaign_id=campaign_id,
                filename=filename,
                error=str(e),
                exc_info=True,
            )
            raise

    async def upload_generated_asset(
        self,
        campaign_id: str,
        product_name: str,
        aspect_ratio: AspectRatio,
        image_bytes: bytes,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Upload generated asset to S3 with organized folder structure

        Returns:
            S3 key path
        """
        try:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"{product_name}_{aspect_ratio}_{timestamp}.jpg"
            s3_key = f"output/{campaign_id}/{product_name}/{aspect_ratio}/{filename}"

            upload_metadata = {
                "campaign-id": campaign_id,
                "product-name": product_name,
                "aspect-ratio": aspect_ratio,
                "generation-timestamp": datetime.utcnow().isoformat(),
                "content-type": "image/jpeg",
            }

            if metadata:
                for key, value in metadata.items():
                    if isinstance(value, (dict, list)):
                        upload_metadata[f"custom-{key}"] = json.dumps(value)
                    else:
                        upload_metadata[f"custom-{key}"] = str(value)

            self.s3_client.put_object(
                Bucket=self.output_bucket,
                Key=s3_key,
                Body=image_bytes,
                ContentType="image/jpeg",
                Metadata=upload_metadata,
            )

            logger.info(
                "generated_asset_uploaded",
                campaign_id=campaign_id,
                product_name=product_name,
                aspect_ratio=aspect_ratio,
                s3_key=s3_key,
                size=len(image_bytes),
            )

            return s3_key

        except Exception as e:
            logger.error(
                "generated_asset_upload_failed",
                campaign_id=campaign_id,
                product_name=product_name,
                error=str(e),
                exc_info=True,
            )
            raise

    async def find_existing_assets(
        self, campaign_id: str, product_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Find existing assets for a campaign/product

        Returns:
            List of asset information dictionaries
        """
        try:
            prefix = f"output/{campaign_id}/"
            if product_name:
                prefix += f"{product_name}/"

            response = self.s3_client.list_objects_v2(
                Bucket=self.output_bucket, Prefix=prefix
            )

            assets = []
            if "Contents" in response:
                for obj in response["Contents"]:
                    # Get object metadata
                    head_response = self.s3_client.head_object(
                        Bucket=self.output_bucket, Key=obj["Key"]
                    )

                    asset_info = {
                        "s3_key": obj["Key"],
                        "filename": obj["Key"].split("/")[-1],
                        "size": obj["Size"],
                        "last_modified": obj["LastModified"],
                        "metadata": head_response.get("Metadata", {}),
                    }

                    assets.append(asset_info)
            prefix = f"input/{campaign_id}/"

            response = self.s3_client.list_objects_v2(
                Bucket=self.input_bucket, Prefix=prefix
            )
            if "Contents" in response:
                for obj in response["Contents"]:
                    # Get object metadata
                    head_response = self.s3_client.head_object(
                        Bucket=self.input_bucket, Key=obj["Key"]
                    )

                    asset_info = {
                        "s3_key": obj["Key"],
                        "filename": obj["Key"].split("/")[-1],
                        "size": obj["Size"],
                        "last_modified": obj["LastModified"],
                        "metadata": head_response.get("Metadata", {}),
                    }

                    assets.append(asset_info)

            logger.info(
                "existing_assets_found",
                campaign_id=campaign_id,
                product_name=product_name,
                assets_count=len(assets),
                assets=assets,
            )

            return assets

        except Exception as e:
            logger.error(
                "find_existing_assets_failed",
                campaign_id=campaign_id,
                product_name=product_name,
                error=str(e),
                exc_info=True,
            )
            return []

    async def download_asset(self, s3_key: str, from_output: bool = True) -> bytes:
        """
        Download asset from S3

        Args:
            s3_key: S3 object key
            from_output: If True, download from output bucket, else from input bucket

        Returns:
            File content as bytes
        """
        try:
            bucket = self.output_bucket if from_output else self.input_bucket

            response = self.s3_client.get_object(Bucket=bucket, Key=s3_key)
            content = response["Body"].read()

            logger.info(
                "asset_downloaded", s3_key=s3_key, bucket=bucket, size=len(content)
            )

            return content

        except Exception as e:
            logger.error(
                "asset_download_failed",
                s3_key=s3_key,
                bucket=bucket,
                error=str(e),
                exc_info=True,
            )
            raise

    async def generate_presigned_url(
        self, s3_key: str, from_output: bool = True, expiration: int = 3600
    ) -> str:
        """
        Generate presigned URL for asset access

        Args:
            s3_key: S3 object key
            from_output: If True, use output bucket, else input bucket
            expiration: URL expiration time in seconds

        Returns:
            Presigned URL
        """
        try:
            bucket = self.output_bucket if from_output else self.input_bucket

            url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": s3_key},
                ExpiresIn=expiration,
            )

            logger.info(
                "presigned_url_generated",
                s3_key=s3_key,
                bucket=bucket,
                expiration=expiration,
            )

            return url

        except Exception as e:
            logger.error(
                "presigned_url_generation_failed",
                s3_key=s3_key,
                error=str(e),
                exc_info=True,
            )
            raise

    async def delete_assets(self, campaign_id: str) -> int:
        """
        Delete all assets for a campaign

        Returns:
            Number of deleted objects
        """
        try:
            deleted_count = 0

            # Delete from both input and output buckets
            for bucket, prefix in [
                (self.input_bucket, f"input/{campaign_id}/"),
                (self.output_bucket, f"output/{campaign_id}/"),
            ]:
                response = self.s3_client.list_objects_v2(Bucket=bucket, Prefix=prefix)

                if "Contents" in response:
                    objects_to_delete = [
                        {"Key": obj["Key"]} for obj in response["Contents"]
                    ]

                    if objects_to_delete:
                        self.s3_client.delete_objects(
                            Bucket=bucket, Delete={"Objects": objects_to_delete}
                        )
                        deleted_count += len(objects_to_delete)

            logger.info(
                "campaign_assets_deleted",
                campaign_id=campaign_id,
                deleted_count=deleted_count,
            )

            return deleted_count

        except Exception as e:
            logger.error(
                "campaign_asset_deletion_failed",
                campaign_id=campaign_id,
                error=str(e),
                exc_info=True,
            )
            raise

    async def get_storage_stats(self) -> Dict[str, Any]:
        """
        Get storage usage statistics

        Returns:
            Storage statistics dictionary
        """
        try:
            stats = {
                "input_bucket": self.input_bucket,
                "output_bucket": self.output_bucket,
                "buckets": {},
            }

            for bucket_name in [self.input_bucket, self.output_bucket]:
                try:
                    response = self.s3_client.list_objects_v2(Bucket=bucket_name)

                    if "Contents" in response:
                        total_objects = len(response["Contents"])
                        total_size = sum(obj["Size"] for obj in response["Contents"])
                    else:
                        total_objects = 0
                        total_size = 0

                    stats["buckets"][bucket_name] = {
                        "object_count": total_objects,
                        "total_size_bytes": total_size,
                        "total_size_mb": round(total_size / (1024 * 1024), 2),
                    }

                except Exception as bucket_error:
                    logger.error(
                        "bucket_stats_failed",
                        bucket=bucket_name,
                        error=str(bucket_error),
                    )
                    stats["buckets"][bucket_name] = {"error": str(bucket_error)}

            return stats

        except Exception as e:
            logger.error("storage_stats_failed", error=str(e), exc_info=True)
            raise
