# 模型模块 API

前缀：`/api/v1/models`。统一响应使用项目标准 envelope。

## 当前实现状态

图片模型统一使用 `model_kind: image`；生图和图片编辑分别通过 `confirmed_capabilities.operations` 中的 `image_generation`、`image_editing` operation 表示。模型记录的 provider、model name、加密 API Key 与可选 `base_url` 是连接配置唯一来源。Agent role 只绑定模型 ID。AICore `media/image` factory 根据 provider 选择 OpenAI、OpenAI-compatible、Google Gemini 或 xAI adapter。Google adapter 使用 `google-genai` 原生多模态 `generate_content`，xAI adapter 使用 xAI 专用图片请求；自定义 `base_url` 传给对应 adapter，探测和 runtime 使用相同地址。

旧 `model_kind=image_generation` 与 `model_kind=image_editing` 记录在兼容期读取时映射为 `image`；新建/更新图片模型写入 `image`。本变更不在探测请求路径内隐式批量改写存量记录。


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

探测结果中 `supported=true` 表示明确支持，`false` 表示明确不支持，`null` 表示探测异常无法判断。聊天模型执行文本和视觉探测；`image_generation` 模型分别探测生图和修图，`image_editing` 模型探测修图。OpenAI-compatible 图片模型使用 `/images/generations` 和 `/images/edits`；Google 图片模型通过 `google-genai` SDK 使用 Gemini 原生 `generate_content` 多模态请求。每项探测独立确认；其他能力探测出错时，不会清除已明确支持的能力。

图片编辑探测会真实调用供应商接口，使用服务端内存生成的 512×512 非透明纯白 PNG，并要求模型将整张图片修改为纯黑色。只有返回 PNG、JPEG 或 WebP、能够正常解码且平均亮度低于探测阈值时，才记录为 `supported=true`；输入尺寸固定为 512×512，但不强制供应商输出尺寸与输入一致，因为 provider 可能按自身默认规格重采样。返回无效图片或内容未明显变暗时记录为 `status=error`、`supported=null`。该请求可能按供应商规则产生图片编辑费用，管理员应在确认能力前考虑探测成本。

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
