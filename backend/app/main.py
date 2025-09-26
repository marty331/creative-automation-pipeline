from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import structlog
import time

from app.config import settings
from app.api.routes import campaigns, assets, health
from app.utils.logger import setup_logging

from sqlmodel import SQLModel, create_engine
from app.models.campaign import *


setup_logging()
logger = structlog.get_logger()

app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="AI-powered creative automation pipeline for social media campaigns",
    docs_url="/api/docs" if settings.debug else None,
    redoc_url="/api/redoc" if settings.debug else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "frontend", "backend"],
)


@app.middleware("http")
async def log_requests(request, call_next):
    start_time = time.time()

    logger.info(
        "request_started",
        method=request.method,
        path=request.url.path,
        client=request.client.host if request.client else "unknown",
    )

    response = await call_next(request)

    process_time = time.time() - start_time
    logger.info(
        "request_completed",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        process_time=round(process_time, 4),
    )

    response.headers["X-Process-Time"] = str(process_time)
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(
        "unhandled_exception",
        path=request.url.path,
        method=request.method,
        error=str(exc),
        exc_info=True,
    )

    if settings.debug:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "detail": str(exc),
                "path": request.url.path,
            },
        )
    else:
        return JSONResponse(status_code=500, content={"error": "Internal Server Error"})


app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(campaigns.router, prefix="/api/v1", tags=["campaigns"])
app.include_router(assets.router, prefix="/api/v1", tags=["assets"])


def create_db_and_tables():
    """Create database tables if they don't exist"""
    from app.config import settings  # Or wherever your DATABASE_URL is

    engine = create_engine(settings.database_url)
    SQLModel.metadata.create_all(engine)


@app.on_event("startup")
async def startup_event():
    logger.info(
        "application_startup",
        app_name=settings.app_name,
        version=settings.version,
        debug=settings.debug,
    )
    create_db_and_tables()


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("application_shutdown")


@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": settings.version,
        "docs": (
            "/api/docs"
            if settings.debug
            else "Documentation not available in production"
        ),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_config=None,  # Use our custom logging setup
    )
