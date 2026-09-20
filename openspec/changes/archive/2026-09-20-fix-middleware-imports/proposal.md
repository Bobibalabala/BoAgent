## Why

`backend/boagent/core/middleware/base.py` 中存在 4 处导入错误，导致运行时会失败：导入了不存在的 `boagent.core.http.errors` 模块（应该是 `exceptions`）和不存在的 `get_logger` 函数（应该使用标准库 `logging.getLogger`）。这些错误会在中间件实际执行权限检查、限流或记录审计/指标时触发 ImportError 或 AttributeError。

## What Changes

- 修复 `base.py` 中的错误模块路径：`boagent.core.http.errors` → `boagent.core.http.exceptions`
- 修复 `base.py` 中不存在的 `get_logger` 导入：改用标准库 `logging.getLogger(__name__)`
- 修正 `AppError` 的参数调用：补充缺失的 `status` 参数，并使用正确的 `code` 值（40300, 42900）
- 添加 `scripts/check_imports.py` 检查脚本，用于自动检测整个后端的导入错误

## Capabilities

### New Capabilities
- `import-checking`: 提供导入错误检查脚本，能够静态分析整个后端代码库，发现模块路径错误、不存在的导入名称、已知错误模式等问题

### Modified Capabilities
<!-- 无现有 capability 的需求变更，只是修复实现错误 -->

## Impact

- **代码修改**：`backend/boagent/core/middleware/base.py` 中 4 处导入和参数调用
- **新增文件**：`scripts/check_imports.py` 检查脚本
- **向后兼容**：完全兼容，仅修复 bug，不改变接口
- **测试影响**：现有使用这些中间件基类的代码（如权限、限流中间件）将能正常运行
