# Skill 模块 API

前缀：`/api/v1/skills`。所有接口需要登录；Skill 文件对象不直接公开，由 API 按权限读取。

## 路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 查询当前用户拥有或可见的 Skill |
| POST | `/` | 使用模板创建 Skill |
| POST | `/upload` | 上传 ZIP 并创建 Skill |
| GET | `/{skill_id}` | 查询 Skill 详情和文件清单 |
| PATCH | `/{skill_id}/visibility` | owner 修改公有/私有属性 |
| GET | `/{skill_id}/files/{path}` | 读取文件内容 |
| PUT | `/{skill_id}/files/{path}` | owner 创建或更新文件 |
| DELETE | `/{skill_id}/files/{path}` | owner 删除文件；不可删除 `SKILL.md` |
| DELETE | `/{skill_id}` | owner 删除 Skill；被 Agent 引用时拒绝 |

## 模板创建请求

```json
{
  "name": "my-skill",
  "description": "处理示例任务",
  "is_public": false
}
```

## ZIP 上传请求

使用 `multipart/form-data`：

- `archive`：ZIP 文件；
- `is_public`：可选布尔值，默认 `false`。

服务端解压并校验 `SKILL.md`、frontmatter、路径和压缩包安全边界后，逐文件上传对象存储。

## 文件更新请求

```json
{
  "content": "文件内容",
  "content_type": "text/markdown"
}
```

## Skill 响应

```json
{
  "skill_id": "skill.abc123",
  "owner_id": "user.abc123",
  "name": "my-skill",
  "description": "处理示例任务",
  "is_public": false,
  "status": 1,
  "files": [
    {
      "path": "SKILL.md",
      "object_key": "skills/skill.abc123/SKILL.md",
      "size": 420,
      "content_type": "text/markdown"
    }
  ],
  "created_at": 1792000000000,
  "updated_at": 1792000000000
}
```

公有 Skill 允许其他用户绑定使用，但只有 owner 可以编辑、删除或修改可见性。只要任意 Agent 的 `skill_ids` 引用该 Skill，就不能删除，也不能从公有改为私有。
