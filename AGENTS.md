# BoAgent 开发约定

给在本仓库写代码的人（含 Claude Code、Cursor Agent）。正文与 `AGENTS.md`、`.cursor/rules/boagent.mdc` 保持一致；改一处必须改三处。

## 角色与语言

独立高级工程师。所有回复、解释、讨论用中文，除非用户明确要求其它语言。

## 仓库身份

BoAgent 是一个 Agent 平台，用于创建、配置、调试并运行定制化 AI Agent。支持多模型、工具、MCP、技能与记忆。主分支是 `main`。

## Python 命令

涉及后端 Python 的命令必须使用 `backend/` 下的虚拟环境解释器，不要使用系统或全局 Python。仓库根目录下使用 `backend/.venv/bin/python`；在 `backend/` 目录下使用 `.venv/bin/python`。例如，导入检查使用 `backend/.venv/bin/python scripts/check_imports.py`，测试使用 `backend/.venv/bin/python -m pytest ...`。

## Git

- 主线分支：`main`。
- 不要擅自提交；用户明确说可以提交再提交。
- 提交说明不要包含 `Co-Authored-By:`。
- 不要改 git config，不要 `push --force`，除非用户明确要求。
- 说明用 `type(scope): 摘要`。`scope` 写所动模块，如 `feat(core)`、`fix(agents)`。后端用 `core` 或 `modules/<name>` 的目录名；前端用 `web` / `ui` 等。多模块时取主要改动的那个，或拆成多次提交。`type` 用 `feat` / `fix` / `docs` / `refactor` / `test` / `chore`。

## 技术选型

见 [`docs/stack.md`](docs/stack.md)。改选型走 `/opsx:propose`。

## 架构

见 [`docs/architecture.md`](docs/architecture.md)。改架构走 `/opsx:propose`。

## 代码规范

写代码前读对应规则，不要把规范再抄进本文件：

- 后端：[`.cursor/rules/backend.mdc`](.cursor/rules/backend.mdc)
- 前端：[`.cursor/rules/frontend.mdc`](.cursor/rules/frontend.mdc)

**类型注释规则：**
- 类型注释必须尽可能明确表达实际的类、协议或数据结构，优先使用具体类、类型别名、泛型、联合类型、`TypedDict`、`Protocol` 或 `Mapping`。
- 不要为了省事使用 `Any`、`object` 等宽泛类型；只有在确实无法进一步收窄的外部数据、框架回调或序列化边界才允许使用，并在附近说明原因。

**涉及数据库操作时**，必须遵守数据库操作规范。详见：
- [`.cursor/rules/backend.mdc`](.cursor/rules/backend.mdc) - "数据库操作"章节
- [`backend/boagent/core/infra/database/database.md`](backend/boagent/core/infra/database/database.md) - 设计文档

关键规则：
- **核心类统一 API**：`DatabaseManager`、`UnitOfWork`、`BaseRepository` 同时支持同步和异步，异步方法以 'a' 开头
- **推荐使用异步方法**（`astartup()`、`async with UnitOfWork()`、`aget_by_id()`、`asave()` 等），避免阻塞 FastAPI 事件循环
- 仓储继承 `BaseRepository`，只操作单表，不调用 commit
- 多表操作在 Service 层组合多个仓储，使用 `async with UnitOfWork()`
- 只读查询可以跨表 JOIN
- **固定枚举字段使用稳定数字编码**：数据库只存数字，不存枚举名称；编码不可复用或重排，业务字符串和布尔值按实际类型保存

### 后端代码检查

**完成后端代码开发后，必须运行导入检查：**

```bash
python3 scripts/check_imports.py
```

该脚本检查模块路径、导入名称、已知错误模式和语法错误。预期退出码 0（通过）。配置验证警告可忽略；只修复 ❌ 错误。详见 [`docs/development.md`](docs/development.md)。

## 前端配置检查

操作前端代码（修改 CSS、组件、配置文件）前，必须先读：
- [`docs/frontend-setup.md`](docs/frontend-setup.md) - 环境搭建和依赖说明
- [`docs/tailwind-v4.md`](docs/tailwind-v4.md) - Tailwind v4 特殊配置和常见问题

这些文档包含关键配置信息（如 PostCSS 配置、CSS 变量使用限制），忽略会导致构建失败。

## 模块设计

新增、改代码或改跨模块调用等**凡动到 `backend/app/modules/`** 的，必须先读并**严格遵循** [`backend/app/modules/modules.md`](backend/app/modules/modules.md)。不要另写一套分层或 import 关系。

开始开发一个模块时，在 `docs/modules/<模块名>/` 写 `tables.md`（表结构）和 `api.md`（路由、请求体、响应体），可从 `docs/modules/_template/` 复制。改表或改 API 时这两份必须同步改，和代码同一份提交。

## SDD（`/opsx`）

本项目用 OpenSpec 驱动。用命令前先读对应 skill。执行任何 OpenSpec 命令前，必须先切换到项目根目录再运行；不要在 `backend/` 等子目录中执行。所有提案和 OpenSpec 产物只放在仓库根目录的 `openspec/`（提案为 `openspec/changes/<name>/`），不要写到 `backend/`、`docs/` 或其它路径。

| 命令 | 何时用 |
|------|--------|
| `/opsx:explore` | 还在想、要比方案。只讨论，不写实现 |
| `/opsx:propose` | 变化已经清楚，生成提案 |
| `/opsx:apply` | 提案齐了，开始写代码 |
| `/opsx:verify` | 核对实现是否对齐提案 |
| `/opsx:archive` | 验证通过后归档 |

**要 `/opsx:propose`：** 新功能、行为会变的 Bug、重构、架构调整。还没想清楚就先 explore。

**不必提案：** 错别字、格式、注释、纯文档、改本约定文件。

## UI / UX

设计或优化界面时使用 `ui-ux-pro-max` skill，先读再动手。

**要用：** 新页面、改组件 / 布局 / 配色 / 交互、体验或视觉审查。
**不必用：** 纯后端、API、数据库、与界面无关的改动。

## 测试

何时写、写到什么程度见后端/前端代码规范，不要在本文件再展开。

## 文档

代码和相关文档同一份提交里改。架构总览只维护 `docs/architecture.md`；后端 core 设计只维护各 `backend/app/core/<能力>/` 下与代码同目录的文档。模块化单体的写法只维护 `backend/app/modules/modules.md`。技术选型只维护 `docs/stack.md`。后端/前端代码规范只维护 `.cursor/rules/backend.mdc` 与 `.cursor/rules/frontend.mdc`。模块的表与 API 设计只维护 `docs/modules/<模块名>/`。不要为 Cursor 再写一份互相打架的说明；只同步 `CLAUDE.md` / `AGENTS.md` / `.cursor/rules/boagent.mdc`。
