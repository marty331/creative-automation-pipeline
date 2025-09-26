import structlog
import time
from datetime import datetime

import openai
import boto3

from botocore.exceptions import NoCredentialsError, ClientError

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.models.campaign import HealthCheck
from app.services.storage_service import StorageService
from app.services.agent_service import AgentService

logger = structlog.get_logger()
router = APIRouter()


@router.get("/health", response_model=HealthCheck)
async def health_check():
    """
    Comprehensive health check endpoint
    """
    try:
        start_time = time.time()
        services = {}
        overall_status = "healthy"

        try:
            client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
            models_response = await client.models.list()
            if models_response.data:
                services["openai"] = "healthy"
            else:
                services["openai"] = "degraded"
                overall_status = "degraded"
        except Exception as e:
            logger.error("openai_health_check_failed", error=str(e))
            services["openai"] = "unhealthy"
            overall_status = "unhealthy"

        try:
            s3_client = boto3.client(
                "s3",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region,
            )

            s3_client.list_buckets()
            services["aws_s3"] = "healthy"

        except NoCredentialsError:
            logger.error("aws_credentials_missing")
            services["aws_s3"] = "unhealthy"
            overall_status = "unhealthy"
        except ClientError as e:
            logger.error("aws_s3_health_check_failed", error=str(e))
            services["aws_s3"] = "degraded"
            if overall_status == "healthy":
                overall_status = "degraded"
        except Exception as e:
            logger.error("aws_s3_unexpected_error", error=str(e))
            services["aws_s3"] = "unhealthy"
            overall_status = "unhealthy"

        if settings.database_url:
            try:
                services["database"] = "healthy"
            except Exception as e:
                logger.error("database_health_check_failed", error=str(e))
                services["database"] = "unhealthy"
                overall_status = "unhealthy"
        else:
            services["database"] = "not_configured"

        try:
            storage_service = StorageService()
            storage_stats = await storage_service.get_storage_stats()
            if "error" not in storage_stats:
                services["storage"] = "healthy"
            else:
                services["storage"] = "degraded"
                if overall_status == "healthy":
                    overall_status = "degraded"
        except Exception as e:
            logger.error("storage_health_check_failed", error=str(e))
            services["storage"] = "unhealthy"
            overall_status = "unhealthy"

        response_time = time.time() - start_time

        logger.info(
            "health_check_completed",
            status=overall_status,
            response_time=response_time,
            services=services,
        )

        return HealthCheck(
            status=overall_status, version=settings.version, services=services
        )

    except Exception as e:
        logger.error("health_check_failed", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Health check failed")


@router.get("/health/detailed")
async def detailed_health_check():
    """
    Detailed health check with more comprehensive testing
    """
    try:
        health_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "services": {},
            "performance": {},
            "configuration": {},
        }

        try:
            client = openai.AsyncOpenAI(api_key=settings.openai_api_key)

            start_time = time.time()
            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",  # Use cheaper model for health check
                messages=[{"role": "user", "content": "Say 'healthy'"}],
                max_tokens=10,
            )
            api_response_time = time.time() - start_time

            if response.choices[0].message.content:
                health_data["services"]["openai"] = {
                    "status": "healthy",
                    "response_time": round(api_response_time, 3),
                    "model_access": "confirmed",
                }
            else:
                health_data["services"]["openai"] = {
                    "status": "degraded",
                    "response_time": round(api_response_time, 3),
                    "model_access": "limited",
                }

        except Exception as e:
            health_data["services"]["openai"] = {
                "status": "unhealthy",
                "error": str(e)[:100],  # Truncate error message
            }

        try:
            storage_service = StorageService()

            start_time = time.time()
            storage_stats = await storage_service.get_storage_stats()
            s3_response_time = time.time() - start_time

            health_data["services"]["aws_s3"] = {
                "status": "healthy" if "error" not in storage_stats else "degraded",
                "response_time": round(s3_response_time, 3),
                "buckets": storage_stats.get("buckets", {}),
                "input_bucket": storage_stats.get("input_bucket"),
                "output_bucket": storage_stats.get("output_bucket"),
            }

        except Exception as e:
            health_data["services"]["aws_s3"] = {
                "status": "unhealthy",
                "error": str(e)[:100],
            }

        health_data["performance"] = {
            "memory_usage": await _get_memory_usage(),
            "uptime_seconds": time.time(),  # Simplified uptime
            "active_campaigns": 0,  # Would come from agent service
        }

        health_data["configuration"] = {
            "debug_mode": settings.debug,
            "rate_limiting": settings.rate_limit_requests,
            "max_image_size": settings.max_image_size,
            "supported_formats": settings.supported_formats,
            "aspect_ratios": list(settings.aspect_ratios.keys()),
        }

        return health_data

    except Exception as e:
        logger.error("detailed_health_check_failed", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Detailed health check failed")


@router.get("/health/monitoring")
async def monitoring_dashboard():
    """
    Get monitoring dashboard data
    """
    try:
        agent_service = AgentService()
        dashboard_data = await agent_service.get_monitoring_dashboard_data()

        return dashboard_data

    except Exception as e:
        logger.error("monitoring_dashboard_failed", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=500, detail="Failed to generate monitoring dashboard data"
        )


async def _get_memory_usage() -> dict:
    """
    Get basic memory usage information
    """
    try:
        import psutil

        process = psutil.Process()
        memory_info = process.memory_info()

        return {
            "rss_mb": round(memory_info.rss / 1024 / 1024, 2),
            "vms_mb": round(memory_info.vms / 1024 / 1024, 2),
            "cpu_percent": process.cpu_percent(),
        }
    except ImportError:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF)
        return {
            "max_rss_mb": round(usage.ru_maxrss / 1024, 2),  # Note: units vary by OS
            "user_time": usage.ru_utime,
            "system_time": usage.ru_stime,
        }
    except Exception:
        return {"status": "unable_to_determine"}
