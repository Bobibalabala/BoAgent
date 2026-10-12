"""MCP 管理核心逻辑测试。"""

import pytest

from boagent.core.config.settings import settings
from boagent.core.http.exceptions import BadRequestError
from boagent.modules.mcp.application.service import validate_mcp_url
from boagent.modules.mcp.presentation.schemas import MCPCreateRequest


def test_generated_namespace_shape_is_valid() -> None:
    """默认命名空间符合工具名称格式。"""
    request = MCPCreateRequest(
        name='remote',
        transport='sse',
        url='https://example.com/mcp',
    )
    assert request.tool_namespace is None


def test_mcp_request_rejects_non_positive_timeout() -> None:
    """超时必须为正数。"""
    with pytest.raises(ValueError):
        MCPCreateRequest(
            name='remote',
            transport='sse',
            url='https://example.com/mcp',
            timeout=0,
        )


def test_mcp_url_rejects_loopback_by_default() -> None:
    """默认 SSRF 防护拒绝回环地址。"""
    original = settings.mcp_allow_private_hosts
    settings.mcp_allow_private_hosts = False
    try:
        with pytest.raises(BadRequestError):
            validate_mcp_url('http://127.0.0.1/mcp')
        with pytest.raises(BadRequestError):
            validate_mcp_url('http://localhost/mcp')
    finally:
        settings.mcp_allow_private_hosts = original


def test_mcp_url_allows_loopback_when_dev_switch_on() -> None:
    """本地联调开关开启时放行回环地址。"""
    original = settings.mcp_allow_private_hosts
    settings.mcp_allow_private_hosts = True
    try:
        validate_mcp_url('http://127.0.0.1:63342/sse')
        validate_mcp_url('http://localhost:63342/sse')
    finally:
        settings.mcp_allow_private_hosts = original


def test_mcp_url_rejects_private_network_by_default() -> None:
    """默认拒绝 192.168 等私网地址。"""
    original = settings.mcp_allow_private_hosts
    settings.mcp_allow_private_hosts = False
    try:
        with pytest.raises(BadRequestError):
            validate_mcp_url('http://192.168.1.10/mcp')
    finally:
        settings.mcp_allow_private_hosts = original


def test_mcp_url_rejects_non_http_scheme() -> None:
    """协议必须是 http/https。"""
    with pytest.raises(BadRequestError):
        validate_mcp_url('file:///srv/mcp')


def test_mcp_url_rejects_credentials_in_url() -> None:
    """URL 不得携带用户名密码或 fragment。"""
    with pytest.raises(BadRequestError):
        validate_mcp_url('https://user:pass@example.com/mcp')


def test_mcp_url_accepts_public_host() -> None:
    """公网可路由地址放行。"""
    validate_mcp_url('https://example.com/mcp')


def test_mcp_request_rejects_unknown_transport() -> None:
    """传输类型必须来自支持列表。"""
    with pytest.raises(ValueError):
        MCPCreateRequest.model_validate({
            'name': 'bad',
            'transport': 'websocket',
            'url': 'https://example.com',
        })
