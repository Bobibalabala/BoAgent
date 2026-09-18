# <模块名> API

前缀：`/api/v1/<resources>`。路由风格见后端代码规范。

## 路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | | 列表 |
| POST | | 创建 |
| GET | `/{id}` | 详情 |
| PATCH | `/{id}` | 更新 |
| DELETE | `/{id}` | 删除 |
| POST | `/{id}/<action>` | 命令（如有） |

## 请求体

### 创建 / 更新

```json
{}
```

## 响应体

统一包装见 `docs/stack.md`。`data` 形状：

```json
{}
```
