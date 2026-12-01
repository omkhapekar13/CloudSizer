from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.ml.model_registry import model_registry
from backend.app.services.catalog_service import catalog_service

from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.catalog import router as catalog_router
from backend.app.api.routes.recommendations import router as recommend_router
from backend.app.api.routes.models import router as models_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Load catalog and ML model artifacts once during application startup."""
    logger.info("Starting Cloud Server Recommendation System API...")
    catalog_service.load_catalog()
    model_registry.load_all_models()
    yield
    logger.info("Shutting down Cloud Server Recommendation System API...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS (avoid allow_credentials=True with wildcard '*')
allow_credentials = "*" not in settings.CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(f"Validation error on {request.url}: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "status": "error",
            "message": "Request validation failed.",
            "details": jsonable_encoder(exc.errors())
        }
    )

# Include Routers
app.include_router(health_router, tags=["Health"])
app.include_router(catalog_router, prefix=settings.API_PREFIX, tags=["Catalog"])
app.include_router(recommend_router, prefix=settings.API_PREFIX, tags=["Recommendations"])
app.include_router(models_router, prefix=settings.API_PREFIX, tags=["Models"])

@app.get("/")
def root():
    return {
        "message": "Cloud Server Recommendation System API",
        "health": "/health",
        "docs": "/docs"
    }
