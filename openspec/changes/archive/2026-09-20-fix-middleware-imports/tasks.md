## 1. 修复 base.py 导入错误

- [x] 1.1 修复第 136 行：将 `from boagent.core.logging import get_logger` 改为 `import logging`
- [x] 1.2 修复第 136 行后续：将 `logger = get_logger(__name__)` 改为 `logger = logging.getLogger(__name__)`
- [x] 1.3 修复第 165 行：将 `from boagent.core.http.errors import AppError` 改为 `from boagent.core.http.exceptions import AppError`
- [x] 1.4 修复第 165 行：将 `AppError(code=403, message='Permission denied')` 改为 `AppError(status=403, code=40300, message='Permission denied')`
- [x] 1.5 修复第 227 行：将 `from boagent.core.http.errors import AppError` 改为 `from boagent.core.http.exceptions import AppError`
- [x] 1.6 修复第 227 行：将 `AppError(code=429, message='Too many requests')` 改为 `AppError(status=429, code=42900, message='Too many requests')`
- [x] 1.7 修复第 262 行：将 `from boagent.core.logging import get_logger` 改为 `import logging`
- [x] 1.8 修复第 262 行后续：将 `logger = get_logger(__name__)` 改为 `logger = logging.getLogger(__name__)`

## 2. 验证修复结果

- [x] 2.1 运行检查脚本验证 base.py 不再有导入错误
- [x] 2.2 确认所有导入语句可以正常执行
- [x] 2.3 检查 AuditMiddlewareBase 和 MetricsMiddlewareBase 的 logger 使用是否正常

## 3. 完善检查脚本

- [x] 3.1 确认 scripts/check_imports.py 已存在且可执行
- [x] 3.2 添加执行权限：`chmod +x scripts/check_imports.py`
- [x] 3.3 更新 README 或开发文档，说明如何使用检查脚本
- [ ] 3.4 （可选）添加 pre-commit hook 或 CI 集成示例

## 4. 测试和验证

- [x] 4.1 运行完整的导入检查：`python3 scripts/check_imports.py`
- [x] 4.2 确认退出码为 0（无错误）
- [x] 4.3 手动导入 base.py 中的各个中间件基类，验证无 ImportError
- [x] 4.4 检查是否有其他文件使用了错误的导入模式
