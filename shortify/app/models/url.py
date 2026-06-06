import random
from datetime import datetime, timedelta
from hashlib import md5
from typing import TYPE_CHECKING, List, Optional

from beanie import Document, Indexed, PydanticObjectId
from pydantic import Field

from shortify.app.core.config import settings

if TYPE_CHECKING:
    from shortify.app.schemas import PaginationParams, SortingParams


def generate_ident(url: str, length: int) -> str:
    """生成短码：对 URL 做 MD5 哈希，然后随机取指定长度的字符"""
    digest = md5(url.encode()).hexdigest()
    return "".join(random.choices(digest, k=length))


class ShortUrl(Document):
    """短链接数据模型，对应 MongoDB 中的 urls 集合"""
    ident: Indexed(str, unique=True)  # type: ignore[valid-type]  # 自动生成的短码，唯一索引
    origin: str  # 原始长 URL（重定向目标）
    views: int = 0  # 访问次数，每次重定向时后台 +1
    created_at: datetime = Field(default_factory=datetime.utcnow)  # 创建时间
    expires_at: Optional[  # type: ignore[valid-type]
        Indexed(datetime, expireAfterSeconds=0)  # MongoDB TTL 索引：到期自动删除文档
    ] = None  # 过期时间，None 表示永不过期
    last_visit_at: Optional[datetime] = None  # 最后一次被访问的时间
    slug: Optional[Indexed(str, unique=True)] = None  # type: ignore[valid-type]  # 用户自定义短码（可选）
    user_id: Optional[PydanticObjectId] = None  # 创建者的用户ID，关联 User 表

    @classmethod
    async def shorten(
        cls,
        *,
        url: str,
        slug: Optional[str] = None,
        expiration_days: Optional[float] = None,
        user_id: Optional[PydanticObjectId] = None,
    ) -> "ShortUrl":
        """创建短链接：生成短码 → 计算过期时间 → 插入数据库"""
        return await cls(
            ident=generate_ident(url, settings.URL_IDENT_LENGTH),
            origin=url,
            slug=slug,
            expires_at=(
                datetime.utcnow() + timedelta(days=expiration_days)
                if expiration_days
                else None
            ),
            user_id=user_id,
        ).insert()#往哪插--->cls，cls在上一级谁调用shorten函数谁就是cls
                  #谁调用了shorten，cls就是谁

    @classmethod
    async def get_by_slug(cls, *, slug: str) -> Optional["ShortUrl"]:
        """通过自定义短码查找"""
        return await cls.find_one(cls.slug == slug)

    @classmethod
    async def get_by_ident(cls, *, ident: str) -> Optional["ShortUrl"]:
        """通过自动生成的短码查找"""
        return await cls.find_one(cls.ident == ident)

    @classmethod
    async def get_by_user(
        cls,
        *,
        user_id: PydanticObjectId,
        paging: "PaginationParams",
        sorting: "SortingParams",
    ) -> List["ShortUrl"]:
        """查询某个用户创建的所有短链接（支持分页+排序）"""
        return (
            await cls.find(cls.user_id == user_id)#遍历整个库找符合的user_id，而不是只搜索cls指向的对象
            .skip(paging.skip)
            .limit(paging.limit)
            .sort(
                (sorting.sort, sorting.order.direction),
            )
            .to_list()
        )

    @classmethod
    async def visit(cls, *, instance: "ShortUrl") -> None:
        """记录一次访问：views+1，更新最后访问时间（由 BackgroundTasks 后台调用）"""
        instance.views += 1
        instance.last_visit_at = datetime.utcnow()
        await instance.save_changes()

    @classmethod
    async def increment_views(cls, *, ident: str) -> None:
        """记录一次访问（用于缓存命中场景的后台任务）：通过 ident 查找并 views+1"""
        instance = await cls.find_one(cls.ident == ident)
        if instance:
            instance.views += 1
            instance.last_visit_at = datetime.utcnow()
            await instance.save_changes()

    class Settings:
        name = "urls"  # MongoDB 集合名
        use_state_management = True  # Beanie 状态管理：只保存变更的字段