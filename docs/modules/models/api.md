# 模型模块 API

前缀：`/api/v1/models`。统一响应使用项目标准 envelope。

## 当前实现状态

模型目录已实现普通用户可见查询、管理员 CRUD、复制、探测、能力确认、启用/禁用和软删除。会话、记忆和 Agent 工具运行时不会直接读取模型模块的 ORM，而是通过已发布配置和运行时装配使用模型能力。


| 方法 | 路径 | 权限 | 说明 |
|------|------|------|------|
| GET | `/` | 登录用户 | 查询已启用且未软删除模型 |
| GET | `/admin` | admin | 查询全部未软删除模型及探测摘要 |
| POST | `/admin` | admin | 创建模型并同步执行适用的文本、视觉或生图探测 |
| POST | `/admin/{model_id}/duplicate` | admin | 复制模型配置，服务端复用加密凭据并重置验证状态 |
| PATCH | `/admin/{model_id}` | admin | 更新模型；提交新连接配置时重新探测 |
| POST | `/admin/{model_id}/probe` | admin | 手动同步重新探测 |
| POST | `/admin/{model_id}/confirm` | admin | 确认探测通过的能力 |
| POST | `/admin/{model_id}/enable` | admin | 启用模型 |
| POST | `/admin/{model_id}/disable` | admin | 禁用模型 |
| DELETE | `/admin/{model_id}` | admin | 软删除模型 |

## 创建/更新请求

```json
{
  "provider": "openai_compatible",
  "model_kind": "image_generation",
  "base_url": "https://api.example.com/v1",
  "model_name": "image-model-v1",
  "model_alias": "Image Model V1",
  "description": "企业生图模型",
  "api_key": "sk-secret",
  "tags": ["生图"]
}
```

复制请求只需提供新的模型名称，其它非敏感配置可选；未提供时沿用源记录。服务端复制 API Key 密文，不接收或返回密钥。副本使用新 ID，默认禁用，探测状态为 `unknown`，探测结果与能力确认重置为空，需要独立探测与确认。

```json
{
  "model_name": "vision-model-v3"
}
```

更新时 `api_key` 省略表示保留旧密钥，不能通过普通更新清空密钥。启用使用独立动作接口。

## 探测和确认

探测结果中 `supported=true` 表示明确支持，`false` 表示明确不支持，`null` 表示探测异常无法判断。聊天模型执行文本和视觉探测，`image_generation` 模型执行 OpenAI-compatible `/images/generations` 探测。管理员确认只能选择探测明确支持的能力；视觉或生图探测异常不能直接确认。

```json
{
  "operations": [
    {"name": "image_generation", "input_modalities": ["text"], "output_modalities": ["image"]}
  ],
  "confirmation_note": "生图探测通过"
}
```
```

普通用户响应只包含 `model_id`、provider、model_name、model_alias、description、tags、confirmed_capabilities 和 enabled，不包含 `base_url`、API Key、探测错误或管理员信息。

## 失败语义

- 未登录：`40100`。
- 非管理员访问管理路由：`40300`。
- 模型不存在：模块专用 `40401`。
- 模型已禁用或已删除：`40901`。
- 能力未探测或未确认：`40902`。
- base URL、标签或能力 JSON 非法：`42200`。
