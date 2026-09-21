# Python 代码风格规范

> 本文件定义项目的 Python 代码规范

---

## 导入规范

### 必须使用绝对导入

❌ 禁止:
```python
from .module import Something
from ..package import Something
```

✅ 正确:
```python
from myproject.module import Something
from myproject.package import Something
```

### 导入分组

三组，组间空一行，组内按字母排序：
1. 标准库
2. 第三方库  
3. 项目内部

```python
import os
import sys

from fastapi import FastAPI
from pydantic import BaseModel

from myproject.core import DatabaseManager
from myproject.modules.users import User
```

### 每行只导入一个名称

❌ 禁止:
```python
from myproject.core import DatabaseManager, UnitOfWork, BaseRepository
```

✅ 正确:
```python
from myproject.core import DatabaseManager
from myproject.core import UnitOfWork
from myproject.core import BaseRepository
```

---

## 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| 模块/文件 | `snake_case` | `user_service.py` |
| 类 | `PascalCase` | `UserService` |
| 函数/方法 | `snake_case` | `get_user_by_id` |
| 变量 | `snake_case` | `user_id` |
| 常量 | `UPPER_SNAKE_CASE` | `MAX_RETRY_COUNT` |
| 私有 | `_leading` | `_internal_cache` |
| 布尔 | `is_/has_/can_` | `is_active` |

**异步方法**: 以 `a` 开头
```python
async def astartup(): ...
async def aget_by_id(): ...
```

---

## 类型标注

必须标注公开函数的参数和返回值。

✅ 正确:
```python
def get_user(user_id: str) -> User | None:
    ...
```

使用 Python 3.12+ 语法:
- `list[str]` 不是 `List[str]`
- `dict[str, int]` 不是 `Dict[str, int]`
- `str | None` 不是 `Optional[str]`

---

## 注释规范

解释"为什么"，不复述"做什么"。

```python
def resolve_path(path: str, must_exist: bool = False) -> str:
    """Resolve a user path against a base directory.
    
    :param must_exist: True 时路径不存在则抛错。
    :return: 展开符号链接后的绝对路径。
    """
```

**要点**:
- 首行动词概述，句号结尾
- 只在有参数时写 `:param`
- 类型只写在 type hint 里

---

## 代码格式

- **行宽**: 100 字符
- **缩进**: 4 空格
- **字符串**: 单引号 `'`，docstring 三双引号 `"""`
- **参数**: 2+ 参数时每个单独一行

```python
def create_user(
    name: str,
    email: str,
    age: int = 18,
) -> User:
    ...
```

---

## 其他规则

- 直接判真值: `if items:` 不是 `if len(items) > 0:`
- 捕获具体异常，不用裸 `except:`
- 多行字面量保留尾随逗号
