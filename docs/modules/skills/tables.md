# Skill 模块表结构

| 表名 | 用途 |
|------|------|
| `boagent_skills` | 保存单版本 Skill 元数据和对象存储文件清单 |

## `boagent_skills`

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `skill_id` | VARCHAR(32) | PK | Skill 唯一标识 |
| `owner_id` | VARCHAR(32) | NOT NULL, INDEX | 创建者用户 ID |
| `name` | VARCHAR(64) | NOT NULL | Agent Skills 规范中的名称；由根 `SKILL.md` frontmatter 提取并作为查询索引，不能独立于文件编辑 |
| `description` | TEXT | NOT NULL | Skill 描述；由根 `SKILL.md` frontmatter 提取并作为查询索引，不能独立于文件编辑 |
| `is_public` | BOOLEAN | NOT NULL, DEFAULT FALSE | `FALSE` 私有，`TRUE` 公有；接口层表现为布尔值 |
| `status` | SMALLINT | NOT NULL, DEFAULT 1 | 固定枚举数字编码：`0` 草稿、`1` 就绪、`2` 删除中、`3` 无效 |
| `files` | JSON | NOT NULL | 文件清单，记录 `path`、`object_key`、`size`、`content_type`；服务启动和管理变更时据此恢复本地物化目录 |
| `created_at` | BIGINT | NOT NULL | UTC 毫秒时间戳 |
| `updated_at` | BIGINT | NOT NULL | UTC 毫秒时间戳 |

### `files` 示例

```json
[
  {
    "path": "SKILL.md",
    "object_key": "skills/skill.abc123/SKILL.md",
    "size": 420,
    "content_type": "text/markdown"
  }
]
```

数据库不保存对象存储 bucket。Skill 模块默认使用 `boagent` bucket，由 `domain` 中的存储规则统一定义；数据库只保存完整 `object_key`。服务启动时从该清单将有效 Skill 物化到配置的持久化本地 Skill 根目录；创建、文件更新/删除和 Skill 删除成功后同步更新或清理对应目录。本阶段不建版本表，编辑操作覆盖当前文件。

删除 Skill 或将公有 Skill 改为私有前，必须检查是否存在任意 Agent 的 `skill_ids` 引用；存在引用时操作被拒绝。
