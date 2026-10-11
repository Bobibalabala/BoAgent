## Why

Agent 编辑页目前只能依赖现有工具目录的可用项进行选择，缺少面向绑定场景的完整搜索与绑定状态展示；同时 Agent 保存后的 draft `spec.json` 没有把 `tool_ids` 解析为可执行的工具配置，导致已保存的工具绑定无法直接参与调试或运行时装配。现在需要明确区分编辑态的 ID 绑定关系与运行态的工具快照，保证用户可发现、可选择的工具与执行器实际加载的工具一致。

## What Changes

- 为 Agent 工具绑定提供远程模糊搜索接口，默认列出所有未删除且 `enabled=1` 的工具。
- 在 Agent 编辑页以可滚动列表展示工具名称、描述、类型、实现状态和绑定状态；`implementation_available=0` 的工具可展示但不可新绑定。
- 保持 Agent 编辑记录只保存 `tool_ids`，勾选变化随 Agent 创建或更新一起提交。
- 保存 Agent 时根据 `tool_ids` 查询工具目录，生成包含运行时实例化所需字段的 draft `spec.json` 工具快照。
- 发布时复用同一套工具快照构建与校验逻辑，并拒绝缺失、禁用或实现不可用的工具绑定。
- 保留已绑定但后来不可用的工具 ID，前端明确警告并允许解除绑定，不静默删除。
- 增加前后端测试，覆盖搜索、绑定状态、工具快照生成和运行时实例化配置。

## Capabilities

### New Capabilities
- `agent-tool-binding`: Agent 编辑页的工具目录搜索、滚动选择、绑定状态与保存行为。

### Modified Capabilities
- `tool-management`: 工具目录为 Agent 绑定提供模糊搜索，返回所有未删除且 `enabled=1` 的工具，并包含实现可用性状态；实现不可用的工具可见但不可绑定。
- `agent-runtime-spec`: draft 和 published spec 根据 Agent 的 `tool_ids` 生成可直接装配的工具运行时快照。

## Impact

- 后端工具目录路由、应用服务、仓储及工具管理规格。
- 后端 Agent 应用服务、运行时 spec 存储和执行装配逻辑。
- 前端 Agent 编辑页、Agent 与工具服务类型、工具选择组件及其测试。
- Agent 草稿保存、调试和发布路径的行为与错误提示。
