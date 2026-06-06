from contextlib import asynccontextmanager
from http import HTTPStatus
from typing import Set

from fastapi import FastAPI, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import ORJSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from shortify.app import api
from shortify.app.core.config import settings
from shortify.app.db.redis import init_redis, close_redis
from shortify.app.core.logging import configure_logging
from shortify.app.db import init_db
from shortify.app.schemas.error import APIValidationError, CommonHTTPError


# ===== 应用生命周期：启动时初始化日志和数据库连接 =====
@asynccontextmanager
async def lifespan(application: FastAPI):  # noqa
    configure_logging()  # 配置 structlog 日志
    await init_db.init()  # 连接 MongoDB + 创建索引 + 创建默认管理员
    await init_redis()  # 连接 Redis
    yield  # 应用运行中... yield 之后的代码会在关闭时执行
    await close_redis()  # 关闭 Redis 连接


# API 文档中的标签分组（Swagger UI 里的分类标题）
tags_metadata = [
    {
        "name": "Authentication",
        "description": "Get authentication token",
    },
    {
        "name": "Users",
        "description": "User registration and management",
    },
    {
        "name": "URLs",
        "description": "Shorten and manage URLs",
    },
]

# 所有接口通用的错误响应码（会显示在 API 文档中）
responses: Set[int] = {
    status.HTTP_400_BAD_REQUEST,
    status.HTTP_401_UNAUTHORIZED,
    status.HTTP_403_FORBIDDEN,
    status.HTTP_404_NOT_FOUND,
    status.HTTP_500_INTERNAL_SERVER_ERROR,
}

# ===== 创建 FastAPI 应用实例 =====
app = FastAPI(
    debug=settings.DEBUG,
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="Fast and reliable URL shortener powered by FastAPI and MongoDB.",
    openapi_url=f"/api/{settings.API_V1_STR}/openapi.json",  # 自动生成的 API 规范地址
    docs_url=None,  # 禁用默认文档页面（用自定义的 docs.py 替代）
    redoc_url=None,  # 禁用 ReDoc 文档页面
    default_response_class=ORJSONResponse,  # 用 ORJSON 替代标准 JSON，序列化更快
    openapi_tags=tags_metadata,
    lifespan=lifespan,
    license_info={
        "name": "GNU General Public License v3.0",
        "url": "https://www.gnu.org/licenses/gpl-3.0.en.html",
    },
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Validation Error",
            "model": APIValidationError,
        },
        **{
            code: {
                "description": HTTPStatus(code).phrase,
                "model": CommonHTTPError,
            }
            for code in responses
        },
    },
)

# 挂载静态文件目录（favicon 等）
app.mount("/static", StaticFiles(directory="shortify/app/static"), name="static")

# 注册 API 路由（带 /api/v1 前缀的所有接口：auth、users、urls、docs）
app.include_router(api.router)

# 注册重定向路由（无前缀，直接 /{ident} → 302 跳转）
app.include_router(api.redirect.router)

# ===== CORS 跨域配置：允许指定的前端域名调用 API =====
if settings.CORS_ORIGINS:
    from fastapi.middleware.cors import CORSMiddleware

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,  # 允许的前端域名列表
        allow_credentials=True,  # 允许携带 cookie/token
        allow_methods=["*"],  # 允许所有 HTTP 方法（GET/POST/DELETE 等）
        allow_headers=["*"],  # 允许所有请求头
    )

# ===== 请求追踪中间件：给每个请求分配唯一 ID（X-Request-ID） =====
if settings.USE_CORRELATION_ID:
    from shortify.app.middlewares.correlation import CorrelationMiddleware

    app.add_middleware(CorrelationMiddleware)


# ===== 自定义异常处理：统一错误响应格式 =====
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_, exc: StarletteHTTPException) -> ORJSONResponse:
    """HTTP 异常统一返回 {"message": "错误信息"} 格式"""
    return ORJSONResponse(
        content={
            "message": exc.detail,
        },
        status_code=exc.status_code,
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def custom_validation_exception_handler(
    _,
    exc: RequestValidationError,
) -> ORJSONResponse:
    """请求参数校验失败时，返回自定义格式的 422 错误"""
    return ORJSONResponse(
        content=APIValidationError.from_pydantic(exc).dict(exclude_none=True),
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
    )