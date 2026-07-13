from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import nodes, orchestrations, subscriptions
from .core.config import get_settings
from .core.db import Base, engine, migrate_proxy_nodes
from .core.errors import DomainError, domain_error_handler


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    migrate_proxy_nodes()
    yield


settings = get_settings()
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_exception_handler(DomainError, domain_error_handler)


@app.exception_handler(RequestValidationError)
async def request_validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = []
    for error in exc.errors():
        location = error.get("loc", [])
        field = ".".join(str(item) for item in location if item != "body") or None
        errors.append({"field": field, "message": error.get("msg", "输入无效")})
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "validation_error", "message": "请求参数校验失败", "details": errors}},
    )


if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(nodes.router, prefix="/api")
app.include_router(orchestrations.router, prefix="/api")
app.include_router(subscriptions.router)


@app.get("/api/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "proxy-manager"}
