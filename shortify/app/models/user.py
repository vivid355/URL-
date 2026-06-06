from datetime import datetime
from typing import Optional

from beanie import Document, Indexed
from pydantic import EmailStr
from pydantic.fields import Field

from shortify.app.core.security import create_api_key, verify_password


class User(Document):
    """用户数据模型，对应 MongoDB 中的 users 集合"""
    username: Indexed(str, unique=True)  # type: ignore[valid-type]  # 用户名，唯一索引
    email: Indexed(EmailStr, unique=True)  # type: ignore[valid-type]  # 邮箱，唯一索引
    hashed_password: str  # bcrypt 加密后的密码（数据库里不存明文）
    is_active: bool = True  # 是否启用（False 则无法登录）
    is_superuser: bool = False  # 是否超级管理员
    created_at: datetime = Field(default_factory=datetime.utcnow)  # 注册时间
    api_key: str = Field(default_factory=create_api_key)  # 注册时自动生成一个 API Key

    @classmethod
    async def get_by_username(cls, *, username: str) -> Optional["User"]:
        """通过用户名查找（统一转小写匹配）"""
        return await cls.find_one(cls.username == username.lower())

    @classmethod
    async def get_by_api_key(cls, *, api_key: str) -> Optional["User"]:
        """通过 API Key 查找用户"""
        return await cls.find_one(cls.api_key == api_key.lower())

    @classmethod
    async def authenticate(
        cls,
        *,
        username: str,
        password: str,
    ) -> Optional["User"]:
        """登录验证：查用户 → 比对密码哈希 → 返回用户对象或 None"""
        user = await cls.get_by_username(username=username)
        if not user or not verify_password(password, user.hashed_password):
            return None#如果没查到用户名或者密码和hash_password不匹配，返回none
        return user

    class Settings:
        name = "users"  # MongoDB 集合名
        use_state_management = True  # Beanie 状态管理：只保存变更的字段
