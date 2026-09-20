"""密码哈希与核对。"""

import bcrypt


def hash_password(plain: str) -> str:
    """
    使用 bcrypt 哈希密码。

    Args:
        plain: 明文密码（业务层已校验强度和长度）

    Returns:
        bcrypt 哈希字符串，包含盐

    Raises:
        ValueError: 空字符串或超过 72 字节（bcrypt 限制）

    Notes:
        - 成本因子使用 bcrypt 默认值（当前为 12）
        - 盐自动生成，包含在返回的哈希中
        - 明文不会被记录到日志
    """
    if not plain:
        raise ValueError("Password cannot be empty")

    if len(plain.encode('utf-8')) > 72:
        raise ValueError("Password too long (max 72 bytes)")

    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain.encode('utf-8'), salt).decode('utf-8')


def verify_password(plain: str, hashed: str) -> bool:
    """
    核对明文密码与哈希是否匹配。

    Args:
        plain: 用户输入的明文密码
        hashed: 数据库中存储的 bcrypt 哈希

    Returns:
        True 如果匹配，False 如果不匹配

    Raises:
        ValueError: hashed 格式无效（数据损坏）

    Notes:
        - 核对失败返回 False，由业务层决定错误消息
        - 比对时间固定，防止计时攻击
    """
    if not plain or not hashed:
        raise ValueError("Password and hash cannot be empty")

    try:
        return bcrypt.checkpw(plain.encode('utf-8'), hashed.encode('utf-8'))
    except (ValueError, TypeError) as e:
        # bcrypt 格式错误说明数据库数据损坏
        raise ValueError(f"Invalid bcrypt hash format: {e}") from e
