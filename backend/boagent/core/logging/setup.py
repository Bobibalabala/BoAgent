"""日志系统配置与初始化。

提供 ColoredFormatter 和 setup_logging() 函数。
"""

import logging
import sys

from boagent.core.logging.filters import TraceIdFilter


# ANSI 颜色转义码
class _Colors:
    CYAN = '\033[36m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    RED = '\033[31m'
    MAGENTA = '\033[35m'
    RESET = '\033[0m'


class ColoredFormatter(logging.Formatter):
    """为日志级别添加 ANSI 颜色的 Formatter。

    只对 levelname 字段渲染颜色，其它字段保持原样。
    """

    LEVEL_COLORS = {
        'DEBUG': _Colors.CYAN,
        'INFO': _Colors.GREEN,
        'WARNING': _Colors.YELLOW,
        'ERROR': _Colors.RED,
        'CRITICAL': _Colors.MAGENTA,
    }

    def format(self, record: logging.LogRecord) -> str:
        """格式化日志记录，为 levelname 添加颜色。

        Args:
            record: 日志记录

        Returns:
            格式化后的日志字符串
        """
        # 保存原始 levelname
        original_levelname = record.levelname

        # 为 levelname 包裹颜色
        color = self.LEVEL_COLORS.get(record.levelname, '')
        if color:
            record.levelname = f'{color}{record.levelname}{_Colors.RESET}'

        # 调用父类格式化
        result = super().format(record)

        # 恢复原始 levelname（避免影响其它 Handler）
        record.levelname = original_levelname

        return result


def setup_logging(env: str | None = None, log_color: bool | None = None) -> None:
    """配置全局日志系统。

    - 设置统一的日志格式（包含 trace_id）
    - 根据 ENV 设置日志级别（dev=DEBUG, 其它=INFO）
    - 根据 LOG_COLOR 决定是否启用颜色输出
    - 添加 TraceIdFilter 到所有日志
    - 幂等：重复调用会清理旧配置

    Args:
        env: 环境名称（'dev' / 'prod' 等）。为 None 时尝试从 settings 读取，失败则默认 'dev'
        log_color: 是否启用颜色输出。为 None 时根据 env 自动判断（dev=True, 其它=False）
    """
    # 尝试从 settings 读取配置，失败则使用参数或默认值
    if env is None:
        try:
            from boagent.core.config.settings import settings
            env = settings.app_env
            if log_color is None:
                log_color = settings._log_color_resolved
        except Exception:
            # settings 加载失败（如缺少必需环境变量），使用默认值
            env = 'dev'

    # 解析 log_color 默认值
    if log_color is None:
        log_color = (env == 'dev')

    # 清理旧 Handler，保证幂等性
    root = logging.getLogger()
    root.handlers.clear()

    # 设置日志级别
    if env == 'dev':
        root.setLevel(logging.DEBUG)
    else:
        root.setLevel(logging.INFO)

    # 创建 Handler
    handler = logging.StreamHandler(sys.stdout)

    # 日志格式
    log_format = '%(asctime)s.%(msecs)03d  %(levelname)s [TID: %(tid)s] [%(threadName)s_%(thread)d] %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'

    # 根据 log_color 选择 Formatter
    if log_color:
        formatter = ColoredFormatter(log_format, datefmt=date_format)
    else:
        formatter = logging.Formatter(log_format, datefmt=date_format)

    handler.setFormatter(formatter)

    # 添加 TraceIdFilter
    handler.addFilter(TraceIdFilter())

    # 注册 Handler
    root.addHandler(handler)
