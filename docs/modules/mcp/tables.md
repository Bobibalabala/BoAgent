# MCP 数据表

## `boagent_mcps`

MCP 目录只保存一条可重建连接配置，不保存工具目录。工具能力由 MCP Server 在管理探测、发布和执行边界实时提供。

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| `mcp_id` | `VARCHAR(64)` | 主键 |
| `name` | `VARCHAR(100)` | 展示名称，全局唯一（未删除记录） |
| `description` | `VARCHAR(1000)` | 可选描述 |
| `tool_namespace` | `VARCHAR(64)` | 全局唯一；`^[A-Za-z_][A-Za-z0-9_]*$`；缺省生成 `code_<8位无中划线字符串>` |
| `transport` | `VARCHAR(20)` | `sse`、`streamable_http` 或 `stdio` |
| `url` | `VARCHAR(2048)` | 远程传输必填；只允许 HTTP(S)，经 SSRF 校验 |
| `command` | `VARCHAR(512)` | STDIO 必填，受管理员可执行文件策略限制 |
| `args` | JSON | STDIO 参数列表 |
| `env` | JSON | STDIO 允许的环境变量；敏感值不得明文落库 |
| `cwd` | `VARCHAR(2048)` | STDIO 工作目录，受策略限制 |
| `headers` | JSON | 远程请求头；认证值加密或引用保存 |
| `auth_config` | JSON | 认证类型和引用；不返回密文/明文 |
| `timeout` | `FLOAT` | 正数连接和探测超时 |
| `enabled` | `SMALLINT` | 1 启用，0 停用 |
| `latest_discovery` | JSON | 可选的脱敏摘要，不作为授权依据 |
| `created_by` | `VARCHAR(32)` | 创建者 |
| `created_at` / `updated_at` | `BIGINT` | Unix 毫秒时间戳 |
| `deleted_at` | `BIGINT NULL` | 软删除时间；非空记录不可访问 |

### 传输约束

远程传输只能填写 `url` 和远程 headers，不能填写 command/args/env/cwd；STDIO 只能填写 command/args/env/cwd，不能填写 URL/headers。远程 URL 默认启用 TLS 证书校验，拒绝 localhost、回环、私网、链路本地和 metadata 地址。STDIO 仅管理员可配置，且命令必须在部署配置的 allowlist 中。

### 敏感字段与实时探测

认证 token、API key 和带认证 headers 使用现有 Fernet 加密能力或 credential reference。详情、列表、日志和发布快照只表达 `configured` 或 `[configured]`，绝不返回明文。Discovery 直接连接 Server 返回原始工具名、描述和受大小限制的 input schema，不建立 MCP 工具表；失败时返回稳定错误且不返回堆栈、headers 或凭据。
