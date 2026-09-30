"""全站 Depends，解析 JWT 得到 user_id。"""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.security import HTTPBearer
import jwt

from boagent.core.http.exceptions import UnauthorizedError
from boagent.core.security.jwt import parse_access_token

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> str:
    """校验 Bearer access token 并返回 user_id。"""
    if credentials is None or credentials.scheme.lower() != 'bearer':
        raise UnauthorizedError()

    try:
        return parse_access_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise UnauthorizedError() from exc
