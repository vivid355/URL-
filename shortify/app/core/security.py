import secrets
from datetime import datetime, timedelta
from hashlib import md5
from typing import Any, Optional, Union

from jose import jwt
from passlib.context import CryptContext

from shortify.app.core.config import settings

# bcrypt 密码哈希工具，用于加密和验证密码
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT 签名算法：HMAC-SHA256
ALGORITHM = "HS256"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """比对明文密码和数据库中的哈希密码是否匹配"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """把明文密码加密成哈希值，存入数据库"""
    return pwd_context.hash(password)


def create_access_token(
    subject: Union[str, Any],  # 通常传入 user_id
    expires_delta: Optional[timedelta] = None,  # 过期时长
) -> str:
    """生成 JWT token：把用户ID和过期时间打包，用密钥签名"""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        )
    # payload：token 里携带的数据，exp 必须叫 exp（库自动检查过期），sub 可以随便起名
    payload = {
        "exp": expire,
        "sub": str(subject),
    }
    # encode：把 payload + 密钥 + 算法打包成 token 字符串
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def create_api_key() -> str:
    """生成随机 API Key（MD5 哈希 32 字节随机数）"""
    return md5(secrets.token_bytes(32)).hexdigest()
