## Why

后端已经提供 Skill 的模板创建、ZIP 上传、文件读写和权限控制 API，但前端缺少对应的管理入口，用户无法发现、创建、维护或复用 Skill。现在补齐 Skill 管理界面，可以形成从 Skill 创建到 Agent 绑定的完整闭环，并复用现有工作台和 Agent 编辑器的交互模式。

## What Changes

- 新增 Skill 列表页 `/skills`，展示用户拥有或可见的 Skill，并支持搜索和可见性筛选。
- 新增模板创建和 ZIP 上传入口，支持选择私有或公有可见性，并展示上传、校验和失败状态。
- 新增 Skill 详情页 `/skills/:skillId`，提供文件树和单文件查看/编辑能力。
- 支持 owner 新建、更新和删除 Skill 文件；`SKILL.md` 在界面中不可删除。
- 支持 owner 修改 Skill 公有/私有属性和删除 Skill，并对破坏性操作提供确认和服务端错误提示。
- 非 owner 只能查看公有 Skill，不能编辑文件、修改可见性或删除 Skill。
- 工作台侧栏增加 Skill 管理入口，不限制为管理员角色。
- 新增前端 Skill 类型、服务层和页面组件；Agent 编辑器继续通过现有 Skill 资源选择能力绑定 Skill。
- 首期使用原生文本区域作为文件编辑器，不引入 Monaco 或 CodeMirror。
- 补充前端单元测试以及 Skill 管理界面相关文档。

## Capabilities

### New Capabilities

- `skill-management-ui`: 提供 Skill 列表、创建、ZIP 上传、详情查看、文件编辑和生命周期管理界面。

### Modified Capabilities

- `skill-management`: 补充前端管理界面对既有 Skill 管理 API 的使用约束和用户交互要求。

## Impact

- 前端 `frontend/apps/web/src/pages/`：新增 Skill 列表页和详情页，并接入 React Router。
- 前端 `frontend/apps/web/src/features/skills/`：新增类型、API service、文件树、编辑器、创建和上传组件。
- 前端 `AppSidebar`：增加工作台 Skill 导航项。
- Agent 编辑器中的 Skill 选择入口继续调用 Skill 列表能力，必要时补充公有/私有展示信息。
- 不新增后端接口；依赖现有 `/api/v1/skills` CRUD、文件和可见性接口。
- 影响前端测试、构建和页面文档；不引入新的编辑器依赖或数据库变更。
