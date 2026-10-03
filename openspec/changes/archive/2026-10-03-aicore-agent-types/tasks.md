## 1. Agent Creator 契约与依赖

- [x] 1.1 检查并锁定与项目现有 LangChain/LangGraph 兼容的 DeepAgents 版本，验证 `create_deep_agent` 导入、签名与 planning 能力
- [x] 1.2 定义 `AgentType` 与真正可调用的 `AgentCreator` 类型/Protocol，移除无实际行为的 React/Planning Builder 数据类
- [x] 1.3 实现 Registry，按类型返回 callable，未知类型抛 `UnsupportedAgentTypeError`
- [x] 1.4 将 `react` 注册到 `langchain.agents.create_agent`，将 `planning` 注册到 `deepagents.create_deep_agent`；调用时透传 model/tools/受支持参数，返回底层创建结果
- [x] 1.5 暴露 `get_creator(agent_type)`，包装底层初始化错误为稳定 AICore Agent 初始化错误，且不缓存 Agent 实例

## 2. 测试与文档

- [x] 2.1 测试两种类型返回 callable、核心参数和框架选项透传、底层返回值、未知类型、错误包装及重复调用不共享创建结果
- [x] 2.2 更新 `backend/boagent/core/aicore/aicore.md` 和 AICore 导出，说明 Creator 是框架工厂 callable，Agent 实例由调用方装配时创建；不涵盖 execution/审批
- [x] 2.3 运行 Agent 专项测试、导入检查和全部非集成后端测试，修复本次变更引入的问题
