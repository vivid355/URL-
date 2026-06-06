from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import ORJSONResponse
from fastapi.security import OAuth2PasswordRequestForm

from shortify.app import schemas
from shortify.app.api.v1.deps import get_current_active_user
from shortify.app.core import security
from shortify.app.core.config import settings
from shortify.app.core.security import create_api_key
from shortify.app.models import User
from shortify.app.utils import cbv

router = APIRouter(
    responses={
        401: {
            "description": "Unauthorized, invalid credentials or access token",
        },
    },
)


# ===== JWT 登录接口：用户名+密码 → 返回 token =====
@router.post(
    "/access-token",#用户登录时发送post/api/v1/endpoint/access-token,返回token
    response_model=schemas.AuthToken,
    description="Retrieve an access token for the given username and password.",
)
async def generate_access_token(
    #把post里的body里的username，password赋值给form_data
    form_data: OAuth2PasswordRequestForm = Depends(),  #这里用的是表单Form（），但是当初JSON理解就行。只不过这里的Depends（）代表的是捕获OAuth2PasswordRequestForm里的username和password。
    #不影响你速成项目，见过就行
) -> ORJSONResponse:
    """用户登录：验证用户名密码，成功则返回 JWT token"""
    # 第1步：去数据库验证用户名密码
    user = await User.authenticate(
        username=form_data.username,
        password=form_data.password,
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    elif not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Inactive user",
        )
    # 第2步：生成 JWT token（encode 打包 user_id + 过期时间 + 密钥签名）
    expires_in = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return ORJSONResponse(
        content={
            "access_token": security.create_access_token(
                user.id,  # 用户ID，会被放入 payload 的 sub 字段
                expires_delta=expires_in,  # token 有效期
            ),
            "token_type": "bearer",  # 告诉客户端用 Bearer 方式携带 token
        },
    )


# ===== API Key 生成接口：已登录用户可以生成新的 API Key =====
@cbv(router)#前端登录获取到token之后前端 POST /api/v1/auth/api-key，拿token获取api-key
class BasicUserViews:
    user: User = Depends(get_current_active_user)  # 依赖注入：必须已登录

    @router.post(
        "/api-key",
        response_model=schemas.User,
        status_code=status.HTTP_201_CREATED,
    )
    async def generate_new_api_key(self) -> User:
        """为当前用户生成新的 API Key（旧的会被覆盖）"""
        self.user.api_key = create_api_key()
        await self.user.save_changes()
        return self.user
