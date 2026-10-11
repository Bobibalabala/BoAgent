# tools API

前缀：`/api/v1/tools`。所有路由需要登录。工具类型仅支持 `builtin` 和 `http`；内置工具由服务启动同步，自定义 HTTP 工具由管理员创建。

普通用户可读取未删除且启用的工具目录；实现暂不可用的启用工具仍会显示其状态，但 Agent 不允许新绑定。普通用户不能创建、编辑、启用、禁用或测试工具。管理员工具管理和测试接口使用 `/admin` 路径。

| 方法 | 路径 | 权限 | 说明 |
|------|------|------|------|
| GET | `/` | 登录用户 | 查询启用工具候选目录；支持 keyword 模糊搜索和分页，返回 items 与 total |
| GET | `/{tool_id}` | 登录用户 | 查询可用工具详情；不可用工具按不存在处理 |
| GET | `/admin` | 管理员 | 查询全部未删除工具及状态 |
| GET | `/admin/{tool_id}` | 管理员 | 查询单个工具详情 |
| POST | `/admin` | 管理员 | 创建自定义 HTTP 工具 |
| PATCH | `/admin/{tool_id}` | 管理员 | 更新自定义 HTTP 工具；内置工具拒绝修改 |
| POST | `/admin/{tool_id}/enable` | 管理员 | 启用工具 |
| POST | `/admin/{tool_id}/disable` | 管理员 | 禁用工具 |
| POST | `/admin/{tool_id}/test` | 管理员 | 使用已保存配置测试一次工具 |

## 测试工具

测试请求只允许传入工具调用参数，不允许覆盖 URL、方法、Headers、认证、超时或响应策略。测试使用数据库中已经保存的配置；未保存的编辑草稿不能直接测试。

```json
{
  "arguments": {
    "city": "Shanghai"
  }
}
```

成功响应示例：

```json
{
  "tool_id": "tool_xxx",
  "success": true,
  "status_code": null,
  "duration_ms": 183,
  "response": {"temperature": 23, "condition": "sunny"},
  "truncated": false,
  "error": null
}
```

测试执行复用 Agent HTTP 工具的输入 Schema、参数映射、公开地址校验、超时和响应大小限制。禁用、不可用或删除的工具不会发起请求；错误结果不返回堆栈、请求 Headers 或认证秘密。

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

运行时发布和执行使用 `tool_id`；内置工具从进程内注册表实例化，HTTP 工具从发布快照配置实例化。目录后续禁用或编辑不改变已经发布的 Agent 工具快照，但会阻止新的发布使用不可用工具。
