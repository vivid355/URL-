from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, status
from fastapi.responses import RedirectResponse
from shortify.app.db.redis import get_cached_url, cache_url

from shortify.app.api.v1.endpoints.urls import short_url_not_found
from shortify.app.models import ShortUrl

router = APIRouter(
    # 从 API 文档中隐藏（这是面向用户的跳转功能，不属于 REST API）
    include_in_schema=False,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "Short URL not found",
        },
        status.HTTP_307_TEMPORARY_REDIRECT: {
            "description": "Successfully redirected to the original URL",
        },
    },
)


# ===== 短链接重定向：访问 /{短码} → 302 跳转到原始 URL =====
# response_class=RedirectResponse：return 的字符串会变成浏览器跳转目标地址（302响应）
@router.get("/{ident}", response_class=RedirectResponse)
async def redirect_by_identifier(worker: BackgroundTasks, ident: str) -> str:
    """
    用户访问 http://localhost:8000/abc123 时：
    1. 查数据库找 ident="abc123" 的记录
    2. 找到 → 后台异步 views+1，立刻返回 302 重定向到原始 URL
    3. 没找到 → 返回 404
    """
    # ① 先查 Redis 缓存 — 命中直接返回，零数据库查询
    if cached := await get_cached_url(ident):
        worker.add_task(ShortUrl.increment_views, ident=ident)
        return cached

    # ② 缓存未命中，回源查 MongoDB
    if short_url := await ShortUrl.get_by_ident(ident=ident):
        worker.add_task(ShortUrl.visit, instance=short_url)
        # ③ 回填缓存 — TTL 对齐 expires_at（如果有过期时间）
        ttl = None
        if short_url.expires_at:
            ttl = int((short_url.expires_at - datetime.now(timezone.utc)).total_seconds())
            ttl = max(ttl, 60)  # 最少 60 秒
        await cache_url(ident, short_url.origin, ttl=ttl)
        return short_url.origin

    raise short_url_not_found(ident)