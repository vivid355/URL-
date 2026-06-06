from typing import TYPE_CHECKING

from fastapi import APIRouter, Depends, HTTPException, status

from shortify.app import schemas
from shortify.app.api.v1.deps import (
    get_current_active_superuser,
    get_current_active_user,
)
from shortify.app.models import ShortUrl, User
from shortify.app.utils import cbv, paginate

if TYPE_CHECKING:
    from shortify.app.utils.types import PaginationDict

router = APIRouter()


def short_url_not_found(ident_or_slug: str) -> HTTPException:
    """构造 404 异常：短链接不存在"""
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Short URL with identifier/slug {ident_or_slug!r} not found",
    )


# ===== 普通用户接口：需要登录（get_current_active_user） =====
@cbv(router)
class BasicUserViews:
    user: User = Depends(get_current_active_user)  # 依赖注入：必须已登录且未被禁用

    @router.post("/shorten", response_model=schemas.ShortUrl)
    async def shorten_url(self, payload: schemas.ShortUrlCreate) -> ShortUrl:
        """创建短链接：传入原始 URL，可选自定义 slug 和过期天数"""
        # 如果用户指定了自定义 slug，先检查是否已被占用
        if payload.slug and await ShortUrl.get_by_slug(slug=payload.slug):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The URL associated with this slug already exists",
            )
        # 生成短链接：自动生成 ident 短码 + 写入数据库
        short_url = await ShortUrl.shorten(
            url=payload.url,
            slug=payload.slug,
            expiration_days=payload.expiration_days,
            user_id=self.user.id,
        )
        return short_url#返回格式是ShortUrl而不仅仅是slug或者是ident


# ===== 管理员接口：需要超级管理员权限（get_current_active_superuser） =====
@cbv(router)
class SuperuserViews:
    superuser: User = Depends(get_current_active_superuser)  # 依赖注入：必须是管理员

    @router.get("/", response_model=schemas.Paginated[schemas.ShortUrl])
    async def get_urls(
        self,
        paging: schemas.PaginationParams = Depends(),
        sorting: schemas.SortingParams = Depends(),
    ) -> "PaginationDict":
        """获取所有短链接（分页+排序）"""
        return await paginate(ShortUrl, paging, sorting)

    @router.get("/search/{keyword}", response_model=list[schemas.ShortUrl])
    #FASTAPI自动解析localhost/api/v1/endpoint/keyword，把keyword赋值给keyword: str
    async def search_short_urls(self, keyword: str) -> list[ShortUrl]:
        #把self当成superuser就行。self里面有superuser的所有成员数据
        """按短码模糊搜索（正则匹配，不区分大小写）"""
        results = await ShortUrl.find(
            {"ident": {"$regex": keyword, "$options": "i"}}
        ).to_list()
        return results#传进来的是JSON赋值给keyword，superuser赋值给self
    #根据穿进来的keyword搜索ShortUrl里面有没有。
    #最终返回类型是ShortUrl，搜索范围也是数据库里的所有ShortUrl集合

    @router.get("/search-url/{keyword}", response_model=list[schemas.ShortUrl])
    ##FASTAPI自动解析localhost/api/v1/endpoint/keyword把keyword赋值给keyword: str
    async def search_by_url(self, keyword: str) -> list[ShortUrl]:
        """按原始 URL 模糊搜索"""
        results = await ShortUrl.find(
            {"origin": {"$regex": keyword, "$options": "i"}}
            #遍历数据库里的ShortUrl集合，把所有符合origin的ShortUrl提取出来做成列表返回
        ).to_list()
        return results

    @router.get("/search-all/{keyword}", response_model=list[schemas.ShortUrl])
    async def search_all(self, keyword: str) -> list[ShortUrl]:
        """同时搜索短码和原始 URL"""
        results = await ShortUrl.find(
            {"$or": [
                {"ident": {"$regex": keyword, "$options": "i"}},
                {"origin": {"$regex": keyword, "$options": "i"}},
            ]}#把所有符合origin=keyword，ident=keyword的ShortUrl提取出来返回
        ).to_list()
        return results

    @router.get("/{ident}", response_model=schemas.ShortUrl)
    async def get_short_url(self, ident: str) -> ShortUrl:
        """通过短码查询单条短链接详情"""
        short_url = await ShortUrl.get_by_ident(ident=ident)
        if not short_url:
            raise short_url_not_found(ident)
        return short_url

    @router.delete("/{ident}", status_code=status.HTTP_204_NO_CONTENT)
    async def delete_short_url(self, ident: str) -> None:
        """删除短链接（204 无返回内容）"""
        short_url = await ShortUrl.get_by_ident(ident=ident)
        if not short_url:
            raise short_url_not_found(ident)
        await short_url.delete()

