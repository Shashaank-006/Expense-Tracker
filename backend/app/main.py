import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.database.base import Base
from app.database.session import engine
import app.models  # noqa: F401 - register ORM models for metadata creation
from app.routers import analytics, auth, budgets, expenses, income, receipts, transactions, users

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.environment.lower() == "production" and settings.secret_key.startswith(
        ("dev-only-", "CHANGE_ME")
    ):
        raise RuntimeError(
            "Unsafe SECRET_KEY configured for production. Set a strong random SECRET_KEY in environment."
        )
    Base.metadata.create_all(bind=engine)
    logger.info("Starting %s (env=%s, email_provider=%s)", settings.app_name, settings.environment, settings.email_provider)
    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description=(
        "Production-oriented FastAPI backend for FinSight (Smart Expense Tracker) "
        "featuring Argon2id + JWT authentication, refresh-token rotation/revocation, "
        "email verification & password reset workflows, strict user-level data isolation, "
        "receipt uploads, budgeting, CSV export, and analytics."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    field_errors = {}
    for err in exc.errors():
        loc = [str(part) for part in err.get("loc", []) if part not in ("body", "query", "path")]
        field = ".".join(loc) or "request"
        msg = err.get("msg", "Invalid value.")
        # Strip Pydantic's "Value error, " prefix for cleaner UX messages
        if msg.startswith("Value error, "):
            msg = msg[len("Value error, "):]
        errors.append({"field": field, "message": msg})
        field_errors.setdefault(field, msg)
    first_msg = errors[0]["message"] if errors else "Validation error."
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": first_msg, "errors": field_errors},
    )


@app.exception_handler(IntegrityError)
async def integrity_exception_handler(request: Request, exc: IntegrityError):
    logger.warning("Database integrity error on %s: %s", request.url.path, exc.orig)
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": "A conflicting record already exists."},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    content = {"detail": exc.detail}
    return JSONResponse(status_code=exc.status_code, content=content, headers=exc.headers)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal server error occurred."},
    )


# Health check
@app.get("/health", tags=["Health"], summary="Service health check")
def health_check():
    return {"status": "ok", "service": settings.app_name, "version": "2.0.0"}


# Register versioned API routers
api_prefix = settings.api_v1_prefix
app.include_router(auth.router, prefix=api_prefix)
app.include_router(users.router, prefix=api_prefix)
app.include_router(income.router, prefix=api_prefix)
app.include_router(expenses.router, prefix=api_prefix)
app.include_router(budgets.router, prefix=api_prefix)
app.include_router(transactions.router, prefix=api_prefix)
app.include_router(analytics.router, prefix=api_prefix)
app.include_router(receipts.router, prefix=api_prefix)
