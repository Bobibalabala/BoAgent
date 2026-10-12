# import-checking Specification

## Purpose
TBD

## Requirements

### Requirement: Detect module path errors
检查脚本 SHALL 能够检测到错误的模块导入路径，特别是已知的错误模式（如 `boagent.core.http.errors` 应为 `boagent.core.http.exceptions`）。

#### Scenario: Detect known error pattern
- **WHEN** 代码中存在 `from boagent.core.http.errors import AppError`
- **THEN** 脚本报告错误并提示正确的导入路径 `from boagent.core.http.exceptions import AppError`

#### Scenario: Detect non-existent module
- **WHEN** 代码中导入不存在的 boagent 内部模块
- **THEN** 脚本报告 ImportError 并标注文件位置和行号

### Requirement: Detect non-existent import names
检查脚本 SHALL 能够检测到从模块中导入不存在的名称（如从 `boagent.core.logging` 导入不存在的 `get_logger`）。

#### Scenario: Detect non-existent function import
- **WHEN** 代码中存在 `from boagent.core.logging import get_logger`
- **THEN** 脚本报告错误，说明模块中不存在该名称

#### Scenario: Valid imports pass check
- **WHEN** 代码中导入的名称在模块中确实存在
- **THEN** 脚本不报告错误

### Requirement: Scan entire backend codebase
检查脚本 SHALL 能够递归扫描整个 `backend/` 目录下的所有 Python 文件，排除虚拟环境和缓存目录。

#### Scenario: Scan all Python files
- **WHEN** 执行检查脚本
- **THEN** 脚本扫描所有 `backend/**/*.py` 文件，排除 `__pycache__` 和 `.venv`

#### Scenario: Report file count
- **WHEN** 开始扫描
- **THEN** 脚本显示将要检查的文件总数

### Requirement: Clear error reporting
检查脚本 SHALL 以清晰的格式报告所有发现的错误，包括文件路径、行号和错误描述。

#### Scenario: Error report format
- **WHEN** 发现导入错误
- **THEN** 报告格式为 `❌ <相对路径>:<行号> - <错误描述>`

#### Scenario: Summary statistics
- **WHEN** 检查完成
- **THEN** 显示总结：错误数量、警告数量，以及是否通过检查

### Requirement: Exit code for CI integration
检查脚本 SHALL 在发现错误时返回非零退出码，以便集成到 CI 流程中。

#### Scenario: Exit with error
- **WHEN** 检查发现任何错误
- **THEN** 脚本返回退出码 1

#### Scenario: Exit successfully
- **WHEN** 检查未发现任何错误
- **THEN** 脚本返回退出码 0
