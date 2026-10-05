## 1. 数据库与 Agent 数据模型

- [x] 1.1 为 `boagent_agents` 增加数据库迁移，将 `system_prompt` 文本转换为 JSON `prompt` 对象并移除旧列
- [x] 1.2 更新 Agent ORM、表结构文档和管理模块的数据模型，使 `prompt` 支持 `system` 与 `developer` 字段并保留 `description`
- [x] 1.3 更新 Agent 创建、更新、响应 schema 及服务逻辑，使用 JSON `prompt` 完成创建、编辑、复制和默认值归一化

## 2. 数据库关联与规范化 Spec

- [x] 2.1 实现从 Agent `model_id` 查询关联 Model 记录的应用层流程，并定义无模型和缺失模型的处理
- [x] 2.2 实现规范化 spec builder，生成 `agent_info`、`model`、`prompt`、`agent_config`、`tools`、`mcps`、`skills` 顶层结构
- [x] 2.3 确保 spec 使用模型名称及非敏感模型信息，不写入 `model_id`、description、管理元数据和凭据
- [x] 2.4 保持 spec storage 的 draft 路径、原子写入、删除和启动同步生命周期不变，并接入数据库派生的 spec payload

## 3. 测试与文档

- [x] 3.1 更新 Agent service、router、repository 和 spec storage 测试以覆盖 JSON prompt 及新的字段映射
- [x] 3.2 增加模型关联生成、无模型、空配置、排除敏感/管理字段和原子写入的测试
- [x] 3.3 更新 Agent API、表结构、运行时 spec 及相关 OpenSpec 文档中的 schema 示例和字段说明
- [x] 3.4 运行后端导入检查和非集成测试，修复由字段迁移引起的回归
