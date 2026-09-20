"""签发与校验 JWT。"""

from datetime import timedelta
import jwt

from boagent.core.config.settings import settings
from boagent.core.common.clock import now, now_s


def create_access_token(user_id: str) -> str:
    """
    生成 JWT 访问令牌（HS256）。

    Args:
        user_id: 用户 ID，将作为 sub 声明

    Returns:
        JWT 字符串

    Raises:
        ValueError: user_id 为空

    Payload:
        {
            "sub": user_id,
            "iat": 签发时间（Unix 秒）,
            "exp": 过期时间（Unix 秒）
        }

    Notes:
        - 有效期从 settings.jwt_expire_minutes 读取
        - 不在 payload 中放权限/角色（避免改权限需等 token 过期）
        - 暂不包含 jti，撤销机制以后通过 Redis 黑名单实现
    """
    if not user_id:
        raise ValueError("user_id cannot be empty")

    current = now()
    payload = {
        "sub": user_id,
        "iat": now_s(),
        "exp": int((current + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
    }

    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def parse_access_token(token: str) -> str:
    """
    校验 JWT 并提取 user_id。

    Args:
        token: JWT 字符串（不含 "Bearer " 前缀）

    Returns:
        user_id (payload 中的 sub)

    Raises:
        jwt.ExpiredSignatureError: token 已过期
        jwt.InvalidTokenError: 签名错误、格式错误或其他无效情况
        ValueError: token 为空或 sub 缺失

    Notes:
        - 由 http/deps.py 调用，异常会被转换为 401
        - 不在此处从 Request Header 提取 token
    """
    if not token:
        raise ValueError("Token cannot be empty")

    # PyJWT 会自动校验 exp，过期会抛 ExpiredSignatureError
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=["HS256"],
    )

    user_id = payload.get("sub")
    if not user_id:
        raise jwt.InvalidTokenError("Missing 'sub' claim")

    return user_id
