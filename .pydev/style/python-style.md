# Python 代码风格规范

> 自动生成于 2026-09-21，从项目规则文档提取

## 项目规则

以下规则从项目文档中提取（CLAUDE.md、.cursor/rules/backend.mdc）：

### 导入规范

**禁止相对导入（强制）**

- **必须使用绝对导入**：`from boagent.core.xxx import YYY`
- **禁止相对导入**：`from . import xxx` 或 `from ..module import yyy`
- 相对导入在重构时容易出错且降低可读性

```python
# ✓ 正确
from boagent.core.infra.database import DatabaseManager, UnitOfWork
from boagent.core.infra.cache import RedisClient
from boagent.modules.shared import PublicAgentCapability

# ✗ 错误
from . import module
from .. import parent
from .submodule import Item
```

**导入顺序**

分为三组，每组之间空一行：
1. 标准库
2. 第三方库
3. 项目模块

```python
# 标准库
from typing import Any
from datetime import datetime

# 第三方库
from fastapi import FastAPI
from sqlalchemy import Column

# 项目模块
from boagent.core.infra.database import DatabaseManager
from boagent.core.config import settings
```

### 命名规范

- **模块、函数、变量**：`snake_case`
- **类**：`PascalCase`
- **常量**：`UPPER_SNAKE_CASE`
- **私有成员**：前导 `_`
- **布尔变量**：`is_` / `has_` / `can_` 前缀

### 异步方法命名规范（重要）

**当一个类同时提供同步和异步方法时，异步方法以 'a' 开头**：

- 同步：`startup()`, `get_by_id()`, `save()`, `commit()`
- 异步：`astartup()`, `aget_by_id()`, `asave()`, `acommit()`

```python
class DatabaseManager:
    """同时支持同步和异步。"""
    
    def startup(self) -> None:
        """初始化（同步）。"""
        self._engine = create_engine(url)
    
    async def astartup(self) -> None:
        """初始化（异步）。"""
        self._async_engine = create_async_engine(url)

class BaseRepository(Generic[T]):
    """仓储基类。"""
    
    def get_by_id(self, id: str) -> T | None:
        """同步查询。"""
        return self.session.get(self.model, id)
    
    async def aget_by_id(self, id: str) -> T | None:
        """异步查询。"""
        return await self.session.get(self.model, id)
```

### 类型注解

**公开函数必须标注参数和返回值**

使用 Python 3.12 语法：
- `list[str]` 不用 `List[str]`
- `dict[str, int]` 不用 `Dict[str, int]`
- `str | None` 不用 `Optional[str]`

```python
def process_data(input: str, count: int = 10) -> dict[str, Any]:
    pass

async def fetch_user(user_id: str) -> User | None:
    pass
```

### 注释与文档字符串

**注释原则**：解释为什么、约束、副作用，不复述签名

- **公开 API、有行为的类、非显然逻辑**：写 docstring
- **模块文件头**：一句话职责（`"""密码、令牌、字段加密。"""`）
- **自明的小函数、纯 dataclass**：不写
- **风格**：精简 reST，字段只允许 `:param` / `:return:`

```python
def resolve_path(
    path: str,
    base_dir: str,
    must_exist: bool = False
) -> str:
    """Resolve a user path against a base directory.
    
    :param must_exist: True 时路径不存在则抛错。
    :return: 展开符号链接后的绝对路径。
    """

class AppError(Exception):
    """Business or protocol error mapped to the HTTP envelope."""
    
    def __init__(
        self,
        status: int,
        code: int,
        message: str,
    ) -> None:
        """Bind HTTP status, envelope code, and client-facing message.
        
        :param status: HTTP status written on the response.
        """
```

### 代码组织

**有状态或共享依赖写成类**

- **写成类**：仓储（握着 Session）、UoW、中间件、Settings、service
- **写成函数**：无状态算法（哈希、JWT、加解密）、Depends、响应包装

```python
# ✓ 正确：有状态，写成类
class UserRepository(BaseRepository[UserORM]):
    def find_by_email(self, email: str) -> UserORM | None:
        pass

class UserService:
    def __init__(self, repo: UserRepository):
        self.repo = repo

# ✓ 正确：无状态，写成函数
def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()

def create_access_token(user_id: str) -> str:
    return jwt.encode({"sub": user_id}, settings.jwt_secret)
```

**模块导出**

使用 `__all__` 明确导出：

```python
"""数据库层。"""

from boagent.core.infra.database.session import DatabaseManager
from boagent.core.infra.database.unit_of_work import UnitOfWork
from boagent.core.infra.database.repository import BaseRepository

__all__ = [
    "DatabaseManager",
    "UnitOfWork",
    "BaseRepository",
]
```

## 检查工具

完成后端开发后运行：

```bash
python3 scripts/check_imports.py
```

预期退出码：0（通过）

检查项：
- 模块路径正确性
- 导入名称正确性
- 禁止相对导入
- 已知错误模式
