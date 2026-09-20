## Why

开发和部署时需要频繁启动前后端服务，手动在多个终端窗口执行命令效率低下且容易出错。需要一个统一的服务管理脚本来简化本地开发和运维流程。

## What Changes

- 创建 `scripts/boagent.sh` 服务管理脚本
- 支持启动、停止、重启、查看状态、查看日志等操作
- 支持通过命令行参数配置前后端端口
- 支持独立启动/停止前端或后端服务
- 进程管理通过 PID 文件实现，存储在 `.run/` 目录
- 日志输出到 `.run/logs/` 目录

## Capabilities

### New Capabilities
- `service-management-script`: 项目服务管理脚本，提供启动、停止、重启、状态查询、日志查看等功能

### Modified Capabilities
<!-- 无需修改现有 capabilities -->

## Impact

**新增文件：**
- `scripts/boagent.sh` - 服务管理主脚本

**运行时目录：**
- `.run/` - PID 文件和日志存储（已在 `.gitignore`）
  - `backend.pid` / `frontend.pid` - 进程 ID 文件
  - `logs/backend.log` / `logs/frontend.log` - 服务日志

**无影响：**
- 不修改现有代码
- 不影响现有启动方式（手动启动仍可用）
- 纯工具层面的增强
