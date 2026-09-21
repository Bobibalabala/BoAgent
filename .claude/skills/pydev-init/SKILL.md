---
name: pydev-init
description: 自动扫描项目并生成 PyDev 配置，将项目规则补充到各个 skill 中
license: MIT
compatibility: Requires .pydev directory structure
metadata:
  author: pydev
  version: "1.0"
---

# PyDev Init - 自动初始化配置

扫描项目并生成 PyDev 配置文件，**将项目现有的开发规则补充到各个 skill 的 SKILL.md 中**。

## 核心功能

1. **扫描项目规则文档**
2. **询问用户确认检查白名单**
3. **生成配置文件**
4. **将项目规则补充到对应的 skill 中**

## 执行步骤

### 第一阶段：扫描项目规则

#### 1. 查找项目规则文档

扫描以下位置查找开发规则：

**常见规则文档位置**：
- `CLAUDE.md` / `AGENTS.md` / `CURSOR.md` - 项目开发约定
- `.cursor/rules/*.mdc` - Cursor 规则文件
- `docs/development.md` / `docs/guidelines.md` - 开发文档
- `docs/architecture.md` - 架构文档
- `docs/stack.md` - 技术栈文档
- `CONTRIBUTING.md` - 贡献指南
- `README.md` - 项目说明（可能包含规则）
- `backend/*/modules.md` - 模块设计文档
- `backend/*/database.md` - 数据库设计文档

**示例扫描代码**：
```python
from pathlib import Path

rule_files = []
patterns = [
    "CLAUDE.md", "AGENTS.md", "CURSOR.md",
    ".cursor/rules/*.mdc",
    "docs/development.md", "docs/architecture.md", "docs/stack.md",
    "backend/**/modules.md", "backend/**/database.md",
    "CONTRIBUTING.md"
]

for pattern in patterns:
    for file in Path.cwd().rglob(pattern):
        rule_files.append(file)
```

#### 2. 提取规则内容

从找到的文档中提取：

**代码风格规则** → 补充到 `pydev-style` skill：
- 导入规范（绝对/相对导入）
- 命名规范（函数、类、变量）
- 类型注解要求
- 文档字符串规范
- 异步方法命名模式

示例提取：
```
从 CLAUDE.md 中找到：
"不要使用相对导入，必须使用绝对导入 from boagent.core.xxx import YYY"

提取规则：
- 禁止相对导入
- 使用 from boagent.core.xxx import YYY 格式
```

**架构约束** → 补充到 `pydev-arch` skill：
- 模块化模式（模块化单体、微服务等）
- 分层规则（整洁架构、MVC 等）
- 模块间依赖规则
- 跨模块调用方式

示例提取：
```
从 modules.md 中找到：
"模块间不直接导入，通过 public.py 暴露端口"

提取规则：
- 跨模块依赖通过 public.py + shared.py
- 不允许直接导入其他模块内部实现
```

**项目资源** → 补充到 `pydev-resource` skill：
- 数据库相关（DatabaseManager、UnitOfWork、BaseRepository）
- 缓存相关（RedisClient）
- 认证相关（JWT、加密）
- HTTP 相关（异常处理、响应封装）

示例提取：
```
从 database.md 中找到：
"推荐使用异步方法，异步方法以 'a' 开头"
"仓储继承 BaseRepository，只操作单表"

提取规则：
- 优先使用异步方法（aget_by_id, asave）
- 仓储单一职责
```

**检查规则** → 补充到 `pydev-check` skill：
- 必须运行的检查项
- 检查脚本位置
- 何时检查

示例提取：
```
从 CLAUDE.md 中找到：
"完成后端代码开发后，必须运行导入检查：python3 scripts/check_imports.py"

提取规则：
- 开发完成后运行 check_imports.py
- 预期退出码 0
```

**开发工作流** → 补充到 `pydev-guide` skill：
- 开发流程
- Git 提交规范
- 测试要求
- 文档要求

示例提取：
```
从 CLAUDE.md 中找到：
"所有功能开发必须编写测试用例。测试与代码同一份提交"
"提交说明用 type(scope): 摘要 格式"

提取规则：
- 功能开发必须有测试
- commit 格式：feat(core): xxx
```

#### 3. 展示扫描结果

```
发现以下规则文档：
  ✓ CLAUDE.md (1500 行)
  ✓ .cursor/rules/backend.mdc (800 行)
  ✓ docs/architecture.md (300 行)
  ✓ backend/boagent/modules/modules.md (200 行)

提取到的规则：
  代码风格: 8 条
  架构约束: 12 条
  项目资源: 6 个
  检查规则: 3 条
  工作流: 5 条
```

### 第二阶段：确定检查白名单

#### 1. 检测代码目录

扫描项目找到可能的代码目录：

```python
def scan_code_dirs():
    root = Path.cwd()
    code_dirs = []
    
    # 常见代码目录
    for pattern in ['backend', 'src', 'lib', 'app']:
        if (root / pattern).exists():
            py_files = list((root / pattern).rglob("*.py"))
            if py_files:
                count = len([f for f in py_files if '.venv' not in str(f)])
                code_dirs.append({
                    'path': pattern,
                    'file_count': count
                })
    
    # 包目录（有 __init__.py）
    for item in root.iterdir():
        if item.is_dir() and (item / "__init__.py").exists():
            if item.name not in ['.venv', 'venv', 'tests']:
                py_files = list(item.rglob("*.py"))
                code_dirs.append({
                    'path': item.name,
                    'file_count': len(py_files)
                })
    
    return code_dirs
```

#### 2. 询问用户确认检查路径

**必须使用 AskUserQuestion 让用户选择**：

```python
options = []
for dir_info in detected_dirs:
    options.append({
        "label": dir_info['path'],
        "description": f"包含 {dir_info['file_count']} 个 Python 文件"
    })

AskUserQuestion(questions=[{
    "question": "需要检查哪些代码目录？（PyDev 检查工具只会检查这些目录）",
    "header": "检查白名单",
    "multiSelect": True,
    "options": options
}])
```

#### 3. 生成 config.yaml

根据用户选择生成：

```yaml
# PyDev 配置文件
# 自动生成于 2026-09-21

# 检查白名单：只检查这些目录
check_paths:
  - backend/boagent  # 用户选择
  - backend/app      # 用户选择
  
# 排除目录：即使在白名单内也不检查
exclude_dirs:
  - .venv
  - venv
  - __pycache__
  - .git
  - node_modules
  - .pytest_cache
  - dist
  - build
  - .tox
  - .eggs
  - "*.egg-info"

# 项目信息（从扫描中提取）
project:
  name: "BoAgent"
  type: "fastapi"
  python_version: "3.12"

# 代码风格检查（从规则文档提取）
style:
  no_relative_imports: true
  import_order: true
  type_hints: true
  async_prefix: "a"  # 异步方法以 'a' 开头

# 架构检查（从规则文档提取）
architecture:
  pattern: "modular-monolith"
  module_dependencies: true
  layering: true
```

### 第三阶段：补充 Skills

#### 1. 更新 pydev-style skill

将提取的代码风格规则补充到 `.claude/skills/pydev-style/SKILL.md`：

**补充位置**：在 SKILL.md 的 `## 项目规则` 章节

```markdown
## 项目规则

以下规则从项目文档中提取（CLAUDE.md、.cursor/rules/backend.mdc）：

### 导入规范

- **必须使用绝对导入**，禁止相对导入
- 格式：`from boagent.core.xxx import YYY`
- 导入顺序：标准库 / 第三方库 / 项目模块
- 每组之间空一行

### 命名规范

- 函数和变量：`snake_case`
- 类：`PascalCase`
- 常量：`UPPER_SNAKE_CASE`
- 异步方法：以 'a' 开头（`aget_by_id`, `asave`）

### 类型注解

- 所有公共方法必须有类型注解
- 使用新式语法：`list[str]`, `dict[str, int]`, `str | None`

### 文档字符串

- 模块开头简短说明：`"""密码、令牌、字段加密。"""`
- 只在非显而易见时添加注释

### 代码组织

- 使用 `__all__` 明确导出
- 支持同步和异步：`@contextmanager` 和 `@asynccontextmanager`
```

**实现方式**：
```python
# 读取现有 SKILL.md
skill_path = Path(".claude/skills/pydev-style/SKILL.md")
content = skill_path.read_text()

# 生成项目规则章节
project_rules = generate_style_rules(extracted_rules)

# 查找插入位置（在文件末尾或特定标记后）
if "## 项目规则" in content:
    # 替换现有章节
    content = re.sub(
        r"## 项目规则.*?(?=##|$)",
        project_rules,
        content,
        flags=re.DOTALL
    )
else:
    # 追加章节
    content += f"\n\n{project_rules}"

# 写回文件
skill_path.write_text(content)
```

#### 2. 更新 pydev-arch skill

补充架构规则到 `.claude/skills/pydev-arch/SKILL.md`：

```markdown
## 项目架构规则

从 modules.md 和 architecture.md 提取：

### 模块化单体架构

- 单个 FastAPI 进程，按业务竖切模块
- `core/` 是进程底座，业务只在 `modules/<name>/`

### 整洁架构分层

依赖只朝里：
```
presentation (表现层)
    ↓
application (应用层)
    ↓
domain (领域层)
    ↓
infrastructure (基础设施层)
```

### 跨模块依赖

- **模块间不直接导入**
- 通过 `public.py` 暴露端口
- 在 `shared.py` 注册
- 从 `modules.shared` 导入

### 数据库操作

- 仓储继承 `BaseRepository`，只操作单表
- Service 层组合仓储，使用 `UnitOfWork`
- 推荐使用异步方法（`async with UnitOfWork()`）
```

#### 3. 更新 pydev-resource skill

补充资源位置到 `.claude/skills/pydev-resource/SKILL.md`：

```markdown
## 项目资源

从项目代码扫描和文档提取：

### 数据库层

**位置**: `boagent.core.infra.database`

- `DatabaseManager` - 引擎和连接池管理
- `UnitOfWork` - 事务边界管理
- `BaseRepository` - 仓储基类

**使用规范**（从 database.md 提取）：
- 推荐使用异步方法（`astartup()`, `aget_by_id()`, `asave()`）
- 仓储只操作单表，不调用 commit
- Service 层使用 `async with UnitOfWork()` 管理事务

### 缓存层

**位置**: `boagent.core.infra.cache`

- `RedisClient` - Redis 缓存管理器（单例）

**使用规范**：
- 优先使用异步方法（`await cache.aget()`, `await cache.aset()`）
- 使用命名空间（`user:{id}:profile`）

### 安全认证

**位置**: `boagent.core.security`

- `encrypt()` / `decrypt()` - 字段加密
- `hash_password()` / `verify_password()` - 密码哈希
- `create_access_token()` / `parse_access_token()` - JWT 令牌
```

#### 4. 更新 pydev-check skill

补充检查规则到 `.claude/skills/pydev-check/SKILL.md`：

```markdown
## 项目检查规则

从 CLAUDE.md 提取：

### 必须运行的检查

**完成后端代码开发后**：
```bash
python3 scripts/check_imports.py
```

预期退出码：0（通过）

**检查项**：
- 模块路径正确性
- 导入名称正确性
- 禁止相对导入
- 已知错误模式

### 检查配置

基于 `.pydev/config.yaml` 的白名单：
- 只检查 `check_paths` 中的目录
- 自动排除 `exclude_dirs` 中的目录（包括 .venv）
```

#### 5. 更新 pydev-guide skill

补充工作流到 `.claude/skills/pydev-guide/SKILL.md`：

```markdown
## 项目开发工作流

从 CLAUDE.md 提取：

### 测试要求

- **所有功能开发必须编写测试用例**
- 测试与代码同一份提交
- 测试文件位置：`backend/tests/modules/<name>/`

### Git 提交规范

- 格式：`type(scope): 摘要`
- scope 写模块名：`feat(core)`, `fix(agents)`
- type: `feat` / `fix` / `docs` / `refactor` / `test` / `chore`
- 不要包含 `Co-Authored-By:`

### 文档要求

- 代码和相关文档同一份提交
- 模块的表与 API 设计维护在 `docs/modules/<name>/`
- 架构文档只维护 `docs/architecture.md`
```

### 第四阶段：生成配置文件

#### 1. 生成 .pydev/ 目录结构

```
.pydev/
├── config.yaml          # 核心配置
├── style/
│   └── python-style.md  # 代码风格（从规则提取）
├── arch/
│   └── framework.md     # 架构约束（从规则提取）
├── resources/
│   ├── database.md      # 数据库资源（从代码扫描）
│   ├── cache.md         # 缓存资源
│   └── auth.md          # 认证资源
├── guides/
│   ├── getting-started.md
│   └── best-practices.md
└── scripts/
    └── check_relative_imports.py
```

#### 2. 生成初始化报告

创建 `.pydev/INIT_REPORT.md`：

```markdown
# PyDev 初始化报告

生成时间：2026-09-21

## 扫描的规则文档

- ✓ CLAUDE.md (1500 行)
- ✓ .cursor/rules/backend.mdc (800 行)
- ✓ docs/architecture.md (300 行)
- ✓ backend/boagent/modules/modules.md (200 行)
- ✓ backend/boagent/core/infra/database/database.md (150 行)

## 提取的规则

### 代码风格 (8 条)
- 禁止相对导入
- 异步方法以 'a' 开头
- 类型注解必需
- ...

### 架构约束 (12 条)
- 模块化单体架构
- 整洁架构分层
- 跨模块通过 public.py
- ...

### 项目资源 (6 个)
- DatabaseManager (boagent.core.infra.database)
- RedisClient (boagent.core.infra.cache)
- JWT 工具 (boagent.core.security)
- ...

## 检查白名单

用户确认的检查路径：
- backend/boagent (48 个文件)
- backend/app (12 个文件)

排除目录：
- .venv, venv, __pycache__, ...

## 已更新的 Skills

- ✓ pydev-style - 补充了 8 条风格规则
- ✓ pydev-arch - 补充了架构模式和依赖规则
- ✓ pydev-resource - 添加了 6 个资源文档
- ✓ pydev-check - 配置了检查白名单
- ✓ pydev-guide - 补充了工作流规范

## 下一步

运行以下命令开始使用 PyDev：
```bash
/pydev:style       # 查看代码规范
/pydev:arch        # 查看架构约束
/pydev:check       # 运行代码检查
```
```

## 输出格式

```
# PyDev 初始化

## 第一步：扫描项目规则

发现规则文档：
  ✓ CLAUDE.md
  ✓ .cursor/rules/backend.mdc
  ✓ docs/architecture.md
  ✓ backend/boagent/modules/modules.md

提取规则：
  代码风格: 8 条
  架构约束: 12 条
  项目资源: 6 个

## 第二步：确定检查路径

检测到代码目录：
  • backend/boagent (48 个 Python 文件)
  • backend/tests (12 个 Python 文件)

[弹出用户选择对话框]

用户选择：backend/boagent

## 第三步：生成配置

✓ 已生成 .pydev/config.yaml
✓ 已生成代码风格文档
✓ 已生成架构约束文档
✓ 已生成资源文档

## 第四步：补充 Skills

正在更新 skills...
  ✓ pydev-style - 补充了 8 条规则
  ✓ pydev-arch - 补充了架构规则
  ✓ pydev-resource - 添加了资源文档
  ✓ pydev-check - 配置了白名单
  ✓ pydev-guide - 补充了工作流

## 初始化完成！

详细报告：.pydev/INIT_REPORT.md

下一步：
  /pydev:style  - 查看代码规范
  /pydev:arch   - 查看架构约束
```

## 重要约束

1. **只扫描项目文档**，不猜测规则
2. **必须询问用户确认检查路径**
3. **只补充到 PyDev 的 skills**，不修改其他 skills
4. **保留 skill 原有内容**，只追加或替换"项目规则"章节
5. **如果文档不存在，生成基础配置**
6. **自动排除虚拟环境目录**

## 错误处理

- 如果找不到规则文档：生成基础配置，告知用户手动编辑
- 如果用户未选择检查路径：要求至少选择一个目录
- 如果解析文档失败：跳过该文档，继续处理其他文档


