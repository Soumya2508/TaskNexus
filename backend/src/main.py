"""TaskNexus — FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.config.settings import settings
from src.db.session import engine
from src.db.base import Base
from src.cache.redis import init_redis, close_redis
from src.utils.logger import setup_logging, get_logger

# Import all models so they're registered with Base metadata
from src.models import User, Task

# Import routers
from src.modules.auth.router import router as auth_router
from src.modules.tasks.router import router as tasks_router
from src.modules.admin.router import router as admin_router

# Setup structured logging
log_level = "DEBUG" if settings.APP_DEBUG else "INFO"
setup_logging(log_level)
logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    # Startup
    logger.info("app_starting", env=settings.APP_ENV)

    # Create tables (use Alembic in production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("database_tables_created")

    # Seed admin user
    await _seed_admin()

    # Initialize Redis
    await init_redis()

    yield

    # Shutdown
    await close_redis()
    await engine.dispose()
    logger.info("app_shutdown")


async def _seed_admin():
    """Seed a default admin user if one doesn't exist."""
    from sqlalchemy import select
    from src.db.session import AsyncSessionLocal
    from src.utils.hashing import hash_password

    async with AsyncSessionLocal() as session:
        stmt = select(User).where(User.email == settings.ADMIN_EMAIL)
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()

        if not existing:
            admin = User(
                name=settings.ADMIN_NAME,
                email=settings.ADMIN_EMAIL,
                password_hash=hash_password(settings.ADMIN_PASSWORD),
                role="admin",
            )
            session.add(admin)
            await session.commit()
            logger.info("admin_user_seeded", email=settings.ADMIN_EMAIL)
        else:
            logger.info("admin_user_exists", email=settings.ADMIN_EMAIL)


# Create FastAPI app
app = FastAPI(
    title="TaskNexus API",
    description="Production-grade multi-user Task Management System with role-based access control",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler for unhandled errors
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("unhandled_exception", path=str(request.url), error=str(exc))
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "An internal server error occurred",
            "error_code": "INTERNAL_ERROR",
        },
    )


# Include routers under /api/v1
app.include_router(auth_router, prefix="/api/v1")
app.include_router(tasks_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")


# Health check
@app.get("/api/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}
