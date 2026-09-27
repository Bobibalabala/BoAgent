## 1. AICore Tool 基础结构

- [x] 1.1 创建 `boagent/core/aicore/tool` 包及公开导出，保持绝对导入和现有 AICore 包风格。
- [x] 1.2 实现 `BaseAgentTool`，定义名称、描述、Pydantic 参数 Schema、`return_direct` 等适配选项，以及同步/异步执行契约。
- [x] 1.3 定义工具定义错误和转换错误，提供可定位到工具及字段的错误信息。

## 2. 工具校验与 LangChain 转换

- [x] 2.1 实现工具元数据和执行入口校验，拒绝缺少名称、描述、Schema 或执行方法的工具。
- [x] 2.2 实现 Pydantic 输入 Schema 校验，递归检查参数类型、描述、嵌套字段和额外属性策略。
- [x] 2.3 实现 `BaseAgentTool` 到 LangChain `StructuredTool` 的转换，正确映射同步/异步方法和 `return_direct` 等支持选项。
- [x] 2.4 提供可选 `agent_tool` 装饰器，并让装饰器使用与显式工具实例相同的校验和转换路径。

## 3. 内置时间工具

- [x] 3.1 创建 `boagent/builtin_tools/time` 包和时间工具输入 Schema。
- [x] 3.2 使用 `BaseAgentTool` 实现当前 UTC 日期和时间工具，复用 `boagent.core.common.clock`，提供同步与异步入口。
- [x] 3.3 确定并记录时间工具的名称、描述、空参数 Schema 和返回结果格式。

## 4. 测试与文档

- [x] 4.1 为工具模板和元数据校验编写正常路径及缺失字段测试。
- [x] 4.2 为参数 Schema、同步/异步转换、`return_direct` 和装饰器编写测试。
- [x] 4.3 为时间工具编写同步、异步和 LangChain 转换测试，验证 UTC 格式及结果可序列化。
- [x] 4.4 编写 `aicore/tool` 设计文档，说明职责边界、转换方式、内置工具位置和后续扩展边界。
- [x] 4.5 运行导入检查和全部非集成测试，确认 AICore Tool 不依赖 `boagent.modules.*`。
