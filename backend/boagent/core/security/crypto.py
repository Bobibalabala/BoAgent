"""敏感字段可逆加解密。"""

from cryptography.fernet import Fernet, InvalidToken

from boagent.core.config.settings import settings


def encrypt(plain: str) -> str:
    """
    使用 Fernet 加密字符串。

    Args:
        plain: 明文（如 API Key）

    Returns:
        密文（URL-safe base64）

    Raises:
        ValueError: plain 为空

    Notes:
        - 用于必须落库但不能明文的字段（模型供应商密钥等）
        - 不要用于用户密码（用 password.hash_password）
        - 加密结果包含时间戳和完整性校验（HMAC）
        - 不启用 TTL，密钥只要没轮换就一直有效
    """
    if not plain:
        raise ValueError("Plain text cannot be empty")

    f = Fernet(settings.crypto_key.encode('utf-8'))
    return f.encrypt(plain.encode('utf-8')).decode('utf-8')


def decrypt(ciphertext: str) -> str:
    """
    解密 Fernet 密文。

    Args:
        ciphertext: encrypt() 返回的密文

    Returns:
        明文字符串

    Raises:
        InvalidToken: 密文被篡改、密钥错误或格式错误
        ValueError: ciphertext 为空

    Notes:
        - 解密结果应立即使用，不要长期持有或传递
        - 列表/日志中只显示掩码（如 "sk-****1234"）
    """
    if not ciphertext:
        raise ValueError("Ciphertext cannot be empty")

    f = Fernet(settings.crypto_key.encode('utf-8'))
    try:
        return f.decrypt(ciphertext.encode('utf-8')).decode('utf-8')
    except InvalidToken as e:
        # 可能原因：密钥错误、数据被篡改、格式错误
        raise InvalidToken("Failed to decrypt: invalid token or wrong key") from e


def generate_crypto_key() -> str:
    """
    生成新的 Fernet 密钥（用于初始化或密钥轮换）。

    Returns:
        URL-safe base64 编码的 32 字节密钥

    Notes:
        - 仅用于开发/运维工具，不在运行时调用
        - 生成后应设置到环境变量 CRYPTO_KEY
    """
    return Fernet.generate_key().decode('utf-8')


def validate_crypto_key(key: str) -> None:
    """
    校验密钥格式是否合法（启动时调用）。

    Args:
        key: 待校验的密钥字符串

    Raises:
        ValueError: 密钥格式错误

    Notes:
        - 在应用启动时调用，确保配置正确
        - 格式错误应立即崩溃，而非运行时才发现
    """
    try:
        Fernet(key.encode('utf-8'))
    except Exception as e:
        raise ValueError(f"Invalid crypto_key format: {e}") from e
