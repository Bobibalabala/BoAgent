"""用户模块 HTTP 请求与响应模型。"""

from typing import Annotated

from pydantic import AfterValidator
from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field

# bcrypt 只处理前 72 字节，超长密码会被 core 的哈希函数拒绝。
PASSWORD_MAX_BYTES = 72


def _check_password_bytes(value: str) -> str:
    """拒绝超出 bcrypt 处理长度的密码，避免落到 500。"""
    if len(value.encode('utf-8')) > PASSWORD_MAX_BYTES:
        raise ValueError('password is too long')
    return value


Password = Annotated[
    str,
    Field(min_length=1),
    AfterValidator(_check_password_bytes),
]


class RegisterRequest(BaseModel):
    """用户注册请求。"""

    model_config = ConfigDict(extra='forbid')

    username: str = Field(min_length=1, max_length=50)
    password: Password
    email: str | None = Field(default=None, max_length=255)
    nickname: str | None = Field(default=None, max_length=100)


class LoginRequest(BaseModel):
    """用户名密码登录请求。"""

    model_config = ConfigDict(extra='forbid')

    username: str = Field(min_length=1, max_length=50)
    password: Password


class PublicUser(BaseModel):
    """不含凭据的用户资料。"""

    model_config = ConfigDict(from_attributes=True)

    user_id: str
    username: str
    email: str | None
    nickname: str
    role: str
    status: int
    created_at: int
    updated_at: int


class LoginResponse(BaseModel):
    """用户访问令牌和公开资料。"""

    access_token: str
    token_type: str = 'bearer'
    user: PublicUser
