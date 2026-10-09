"""Session Turn 的稳定错误码和安全提示。"""

from typing import Final

TURN_EXECUTION_FAILED: Final[str] = 'turn_execution_failed'
SESSION_BUSY: Final[str] = 'session_busy'
TURN_CANCELLED: Final[str] = 'turn_cancelled'
CLIENT_DISCONNECTED: Final[str] = 'client_disconnected'
MODEL_REQUEST_FAILED: Final[str] = 'model_request_failed'
MODEL_TIMEOUT: Final[str] = 'model_timeout'
TOOL_FAILED: Final[str] = 'tool_failed'
TOOL_TIMEOUT: Final[str] = 'tool_timeout'

ERROR_MESSAGES: Final[dict[str, str]] = {
    TURN_EXECUTION_FAILED: 'Agent 执行失败，请稍后重试',
    SESSION_BUSY: '当前 Session 正在处理上一轮请求',
    TURN_CANCELLED: '本次对话已取消',
    CLIENT_DISCONNECTED: '对话连接已断开',
    MODEL_REQUEST_FAILED: '模型服务暂时不可用，请稍后重试',
    MODEL_TIMEOUT: '模型响应超时，请稍后重试',
    TOOL_FAILED: '工具执行失败，Agent 未能完成本次请求',
    TOOL_TIMEOUT: '工具执行超时，请稍后重试',
}


def error_message(error_code: str) -> str:
    """返回错误码对应的安全用户提示。"""
    return ERROR_MESSAGES.get(error_code, 'Agent 执行失败，请稍后重试')
