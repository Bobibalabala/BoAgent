# tools API

前缀：`/api/v1/tools`。所有路由需要登录。工具类型仅支持 `builtin` 和 `http`；内置工具由服务启动同步，自定义 HTTP 工具由用户创建。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 查询工具目录 |
| GET | `/{tool_id}` | 查询工具详情 |
| POST | `/` | 创建自定义 HTTP 工具 |
| PATCH | `/{tool_id}` | 更新自定义 HTTP 工具；内置工具拒绝修改 |
| POST | `/{tool_id}/enable` | 启用工具 |
| POST | `/{tool_id}/disable` | 禁用工具 |

创建 HTTP 工具请求示例：

```json
{
  "name": "search_weather",
  "description": "查询指定城市的天气。",
  "config": {
    "url": "https://example.com/weather",
    "method": "GET",
    "parameters": [
      {
        "name": "city",
        "description": "城市名称",
        "type": "string",
        "required": true
      }
    ],
    "parameter_mapping": {
      "city": {"location": "query", "name": "city"}
    },
    "response_mode": "json",
    "timeout": 10
  }
}
```

运行时发布和执行使用 `tool_id`；内置工具从进程内注册表实例化，HTTP 工具从发布快照配置实例化。
