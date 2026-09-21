# PyDev 检查脚本

## check_imports.py

全面检查 Python 导入问题。

### 检查项

1. **相对导入** - 禁止使用 `from . import` 或 `from .. import`
2. **模块存在性** - 检查导入的模块是否存在
3. **语法错误** - 检查 Python 语法错误
4. **项目内部模块** - 验证项目内部模块路径是否正确

### 使用方法

```bash
# 在项目根目录运行
python3 .pydev/scripts/check_imports.py
```

### 配置

脚本读取 `.pydev/config.yaml` 配置：

```yaml
# 检查白名单：只检查这些目录
check_paths:
  - backend/boagent
  - backend/tests

# 排除目录
exclude_dirs:
  - .venv
  - venv
  - __pycache__
```

### 特性

- **白名单机制**：只检查配置文件中指定的路径
- **自动排除**：跳过虚拟环境等无关目录
- **智能识别**：自动识别标准库和常见第三方库，避免误报
- **详细输出**：按问题类型分组显示

### 退出码

- `0`：未发现问题
- `1`：发现问题或配置错误

### 依赖

需要安装 PyYAML：

```bash
pip install pyyaml
```

### 输出示例

```
检查路径: backend/boagent, backend/tests
排除目录: .venv, venv, __pycache__, ...

已检查 56 个文件

✓ 未发现问题
```

发现问题时：

```
❌ 发现问题:

📌 相对导入（禁止使用）:
  backend/boagent/module/file.py:10 - from . import something

📌 模块不存在:
  backend/boagent/module/file.py:5 - from boagent.nonexistent import Foo

📌 语法错误:
  backend/boagent/module/file.py:15 - invalid syntax

共 3 处问题
```

