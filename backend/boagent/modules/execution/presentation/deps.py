"""Execution HTTP 依赖。"""

from fastapi import Request

from boagent.modules.execution.application.turn_service import TurnService


def get_turn_service(request: Request) -> TurnService:
    """获取请求级 turn service。"""
    service = getattr(request.app.state, 'turn_service', None)
    if service is None:
        service = TurnService()
        request.app.state.turn_service = service
    return service
