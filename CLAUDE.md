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

**使用 PyDev 命令**：

```bash
/pydev:style       # 查看代码风格规范（开发前必读）
/pydev:arch        # 查看架构约束
/pydev:resource    # 查找项目资源（数据库、缓存等），避免重复造轮子
/pydev:check       # 运行代码检查
/pydev:fix         # 自动修复问题
/pydev:guide       # 查看开发指南
```

PyDev 从项目规则文档中提取规范，帮助 AI 遵守开发约定。配置位置：`.pydev/`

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
# 或使用 PyDev 命令
/pydev:check imports
```

该脚本检查模块路径、导入名称、相对导入、模块存在性和语法错误。预期退出码 0（通过）。详见 [`docs/development.md`](docs/development.md) 和 `.pydev/scripts/README.md`。

**导入规则：**
- **禁止相对导入**：必须使用绝对导入 `from boagent.core.xxx import YYY`
- **不要使用相对导入**：如 `from . import xxx` 或 `from ..module import yyy`
- 相对导入在重构时容易出错且降低可读性，`check_imports.py` 会自动检测并报错

**类型注释规则：**
- 类型注释必须尽可能明确表达实际的类、协议或数据结构，优先使用具体类、类型别名、泛型、联合类型、`TypedDict`、`Protocol` 或 `Mapping`。
- 不要为了省事使用 `Any`、`object` 等宽泛类型；只有在确实无法进一步收窄的外部数据、框架回调或序列化边界才允许使用，并在附近说明原因。

## 前端配置检查

操作前端代码（修改 CSS、组件、配置文件）前，必须先读：
- [`docs/frontend-setup.md`](docs/frontend-setup.md) - 环境搭建和依赖说明
- [`docs/tailwind-v4.md`](docs/tailwind-v4.md) - Tailwind v4 特殊配置和常见问题

这些文档包含关键配置信息（如 PostCSS 配置、CSS 变量使用限制），忽略会导致构建失败。

## 模块设计

新增、改代码或改跨模块调用等**凡动到 `backend/app/modules/`** 的，必须先读并**严格遵循** [`backend/app/modules/modules.md`](backend/app/modules/modules.md)。不要另写一套分层或 import 关系。

开始开发一个模块时，在 `docs/modules/<模块名>/` 写 `tables.md`（表结构）和 `api.md`（路由、请求体、响应体），可从 `docs/modules/_template/` 复制。改表或改 API 时这两份必须同步改，和代码同一份提交。

## SDD（`/opsx`）

本项目用 OpenSpec 驱动。用命令前先读对应 skill。执行任何 OpenSpec 命令前，必须先切换到项目根目录再运行；不要在 `backend/` 等子目录中执行。

**OpenSpec 提案位置规则（严格遵守）：**

- 所有提案和 OpenSpec 产物**必须且只能**放在项目根目录的 `openspec/` 下
- 提案放在 `openspec/changes/<name>/`
- 归档提案放在 `openspec/changes/archive/<name>/`
- **禁止**在 `backend/`、`docs/` 或其它任何子目录创建 openspec 目录
- 使用 `/opsx:init`、`/opsx:propose` 等命令时，必须在项目根目录执行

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

### 测试编写规则

**所有功能开发必须编写测试用例。** 测试与代码同一份提交。

#### 何时写测试

- **必须写**：新功能、Bug 修复、重构、核心逻辑变更
- **可选**：纯文档、配置调整、日志输出

#### 测试规范位置

使用 OpenSpec 开发时：
- 在 `openspec/changes/<name>/specs/<capability>/tests.md` 中编写测试规范
- 包含：测试策略、测试用例（含代码示例）、测试配置
- 参考模板：`openspec/changes/implement-redis-cache/specs/redis-cache/tests.md`

#### 测试用例要求

每个测试用例包含：
1. **测试名称**：清晰描述测试目标
2. **测试代码**：完整的可运行代码
3. **断言**：明确的预期结果

示例：
```python
def test_set_and_get_string():
    """测试基础 KV 操作：设置和获取字符串。"""
    cache = RedisClient()
    
    cache.set("test_key", "test_value")
    value = cache.get("test_key")
    
    assert value == "test_value"
```

#### 测试覆盖范围

- **功能测试**：所有公共方法、主要功能路径
- **边界测试**：空值、最大值、不存在的数据
- **错误场景**：异常输入、超时、并发冲突
- **异步测试**：异步方法必须有对应的异步测试

#### 后端测试

详见 [`.cursor/rules/backend.mdc`](.cursor/rules/backend.mdc) 测试章节。

**完成需求开发后，必须运行测试：**

```bash
python -m pytest tests/ -m "not integration" -v --tb=short
```

该命令运行所有非集成测试（跳过标记为 `@pytest.mark.integration` 的测试），输出详细信息，失败时显示简短错误。

#### 前端测试

详见 [`.cursor/rules/frontend.mdc`](.cursor/rules/frontend.mdc) 测试章节。

## 文档

代码和相关文档同一份提交里改。架构总览只维护 `docs/architecture.md`；后端 core 设计只维护各 `backend/boagent/core/<能力>/` 下与代码同目录的文档。模块化单体的写法只维护 `backend/boagent/modules/modules.md`。技术选型只维护 `docs/stack.md`。后端/前端代码规范只维护 `.cursor/rules/backend.mdc` 与 `.cursor/rules/frontend.mdc`。模块的表与 API 设计只维护 `docs/modules/<模块名>/`。不要为 Cursor 再写一份互相打架的说明；只同步 `CLAUDE.md` / `AGENTS.md` / `.cursor/rules/boagent.mdc`。

**数据库操作规范**只维护 `backend/boagent/core/infra/database/database.md`。`.cursor/rules/backend.mdc` 与 `CLAUDE.md` 的对应章节需要同步。改一处必须改三处。
