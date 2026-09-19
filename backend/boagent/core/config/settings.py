"""读取环境、暴露进程配置。"""

from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore',
    )

    app_env: str = 'dev'
    api_host: str = '0.0.0.0'
    api_port: int = 7778

    # 日志配置：是否启用颜色输出（默认跟随 app_env）
    log_color: bool | None = None

    @property
    def _log_color_resolved(self) -> bool:
        """解析 log_color 的实际值：None 时跟随 app_env。"""
        if self.log_color is None:
            return self.app_env == 'dev'
        return self.log_color

    database_url: str
    redis_url: str
    jwt_secret: str
    jwt_expire_minutes: int = 60 * 24
    crypto_key: str

    s3_endpoint: str
    s3_access_key: str
    s3_secret_key: str
    s3_bucket: str

    cors_origins: list[str] = ['http://localhost:7777']


settings = Settings()
