from typing import Optional, cast

from beanie import PydanticObjectId
from fastapi import Depends, status
from fastapi.exceptions import HTTPException
from fastapi.security import APIKeyQuery, OAuth2PasswordBearer
from jose import jwt
from pydantic import ValidationError

from shortify.app import schemas
from shortify.app.core import security
from shortify.app.core.config import settings
from shortify.app.models import User

# 从请求 Header 的 "Authorization: Bearer <token>" 中自动提取 token 字符串
bearer_token = OAuth2PasswordBearer(
    tokenUrl=f"/api/{settings.API_V1_STR}/auth/access-token",
    auto_error=False,  # 没有 token 时不自动报错，交给下面的逻辑处理
)
# 从请求 URL 的 ?api_key=xxx 中提取 API Key
api_key_query = APIKeyQuery(name="api_key", auto_error=False)

#根据token查询对应id返回user
async def authenticate_bearer_token(token: str) -> Optional[User]:
    """验证 JWT token，返回对应的用户对象。流程：验签+检查过期 → 提取用户ID → 查数据库"""
    try:
        # decode：验签（token是否被篡改）+ 检查过期（exp是否超时）+ 拆包返回 payload 字典
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[security.ALGORITHM],
        )
        # 用 Pydantic 校验 payload 结构，提取 sub（用户ID）
        data = schemas.AuthTokenPayload(**payload)
    except (jwt.JWTError, ValidationError):
        # 签名不对、过期、格式错 → 403
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
        ) from None
    else:
        # 用 payload 里的用户ID 去数据库查出完整用户对象
        return await User.get(cast(PydanticObjectId, data.sub))
#通过token查到user


#根据key或者token调用authenticate_bearer_token查询user或者调用get_by_api_key查询user
async def get_current_user(
    api_key: Optional[str] = Depends(api_key_query),
    token: Optional[str] = Depends(bearer_token),
) -> User:
    """识别当前请求的用户：优先用 API Key，其次用 Bearer Token"""
    if api_key:  # API Key 优先级高于 Bearer Token
        user = await User.get_by_api_key(api_key=api_key)
    elif token:
        user = await authenticate_bearer_token(token)
    else:
        # 既没有 API Key 也没有 Token → 未认证
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authenticated",
        )
    if not user:
        if api_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid API key",
            )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user

#注入get_current_user的user，验证是否active，返回user
def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """权限层级1：要求用户已登录且未被禁用"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user",
        )
    return current_user

#验证是否is_superuser，返回user
def get_current_active_superuser(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """权限层级2：要求用户是超级管理员（依赖层级1，所以也要求已登录+未禁用）"""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user doesn't have enough privileges",
        )
    return current_user
