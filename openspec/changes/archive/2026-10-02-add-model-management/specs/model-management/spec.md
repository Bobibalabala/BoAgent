## ADDED Requirements

### Requirement: 管理员维护平台模型

系统 SHALL 仅允许具备管理员角色的用户创建、更新、探测、确认、启用、禁用和软删除平台模型；普通用户 SHALL 只能读取符合可见性规则的模型摘要。

#### Scenario: 管理员创建模型
- **WHEN** 管理员提交 provider、base_url、model_name、model_alias、API Key、标签和可选描述
- **THEN** 系统校验字段、加密 API Key、创建 disabled 模型并执行同步文本和视觉探测

#### Scenario: 普通用户尝试写入模型
- **WHEN** 普通用户调用任一模型管理写接口
- **THEN** 系统拒绝请求并不创建、修改或探测模型

#### Scenario: 普通用户查询目录
- **WHEN** 普通用户查询模型目录
- **THEN** 系统只返回 enabled=1 且未软删除的模型，并且响应不包含 base_url、API Key、探测错误和管理员内部信息

### Requirement: 模型数据使用单表持久化

系统 SHALL 使用单张 `boagent_models` 表保存模型基础信息、加密 API Key、enabled、tags JSON、probe_status、最近一次 probe_result JSON、confirmed_capabilities JSON、探测摘要和时间字段；系统 SHALL 不在响应或日志中暴露明文 API Key。

#### Scenario: API Key 加密落库
- **WHEN** 管理员创建或替换模型 API Key
- **THEN** 数据库只保存加密密文，服务层探测时短暂解密，查询响应只返回 configured 状态或掩码

#### Scenario: 更新时保留原 API Key
- **WHEN** 管理员编辑模型但未提交新的 API Key
- **THEN** 系统保留已有密文，不将其清空或返回给前端

#### Scenario: 模型软删除
- **WHEN** 管理员删除模型
- **THEN** 系统设置 deleted_at，保留模型数据供历史引用，并从普通用户目录排除

### Requirement: 创建和更新模型时同步探测文本与视觉输入

系统 SHALL 在模型创建和涉及连接配置变更的更新中同步执行文本探测和视觉输入探测；探测 SHALL 使用有限超时并保存最近一次分项结果。探测 SHALL 不自动将模型 enabled 或自动确认能力。

#### Scenario: 文本和视觉探测成功
- **WHEN** 文本请求返回可解析文本且图片输入请求返回可解析文本
- **THEN** 系统保存 probe_status=succeeded，并在 probe_result 中分别记录 text.status=supported 和 vision.status=supported

#### Scenario: 文本成功且视觉明确不支持
- **WHEN** 文本探测成功且服务明确拒绝图片输入
- **THEN** 系统保存 probe_status=succeeded、text.supported=true、vision.status=unsupported、vision.supported=false

#### Scenario: 视觉探测异常
- **WHEN** 文本探测成功但视觉请求超时、网络错误或响应格式无法解析
- **THEN** 系统保存 probe_status=partial、text.status=supported、vision.status=error、vision.supported=null，并保存脱敏错误摘要

#### Scenario: 文本探测失败
- **WHEN** API Key 无效、模型不存在、base_url 不可访问或文本响应无法解析
- **THEN** 系统保存 probe_status=failed、文本失败原因的脱敏摘要，并保持新模型 disabled

#### Scenario: 探测超时
- **WHEN** 任一探测请求超过配置的连接、读取或总超时
- **THEN** 系统终止该探测请求，保存可识别的 timeout 状态，并不得阻塞请求超过总超时上限

### Requirement: 探测结果与管理员确认能力分离

系统 SHALL 将自动探测结论保存于 probe_result，将管理员最终确认且允许业务使用的能力保存于 confirmed_capabilities；只有 confirmed_capabilities 中的能力可以满足 Agent 绑定、发布和执行的能力校验。

#### Scenario: 管理员确认文本能力
- **WHEN** 探测发现文本聊天支持且管理员确认该能力
- **THEN** 系统在 confirmed_capabilities 中保存 chat 的 text 输入和 text 输出能力及确认管理员、时间和备注

#### Scenario: 管理员确认视觉能力
- **WHEN** 探测发现视觉输入支持且管理员确认该能力
- **THEN** 系统在 confirmed_capabilities 中保存 chat 的 text/image 输入和 text 输出能力

#### Scenario: 探测不支持视觉
- **WHEN** vision.status=unsupported
- **THEN** 系统不得将视觉输入能力写入 confirmed_capabilities，普通用户不能按视觉能力使用该模型

#### Scenario: 探测异常时确认能力
- **WHEN** vision.status=error 或 vision.supported=null
- **THEN** 系统拒绝普通能力确认请求，除非未来引入带原因和审计的显式人工覆盖机制

### Requirement: 模型启用状态控制可用性

系统 SHALL 将 enabled 作为管理员控制模型对普通用户和新执行是否开放的开关；禁用或软删除模型时 SHALL 保留已有绑定关系，但 SHALL 拒绝新的 Agent 发布和新的模型执行。

#### Scenario: 管理员启用模型
- **WHEN** 管理员启用未软删除且已具备所需确认能力的模型
- **THEN** 系统将 enabled 设置为 1，使模型出现在普通用户目录

#### Scenario: 禁用已绑定模型
- **WHEN** 管理员禁用已被 Agent 绑定的模型
- **THEN** 系统保留绑定关系，但后续 Agent 发布和执行请求均返回模型不可用错误

#### Scenario: 执行前模型被禁用
- **WHEN** Agent 页面缓存模型仍可用但执行前模型已被管理员禁用
- **THEN** 服务端重新读取模型状态并拒绝执行，不依赖前端缓存

#### Scenario: 未确认能力时启用
- **WHEN** 管理员尝试启用尚未确认基本文本能力的模型
- **THEN** 系统拒绝启用并返回能力未确认错误

### Requirement: 管理员筛选和查看模型状态

管理员界面 SHALL 展示模型别名、供应商、真实模型名称、启用状态、探测状态、标签、已确认能力和最近探测时间，并支持按 provider、enabled、probe_status 和 tag 筛选。

#### Scenario: 管理员查看探测失败模型
- **WHEN** 管理员打开模型管理页面并筛选 probe_status=failed
- **THEN** 页面展示失败模型和脱敏错误摘要，并提供编辑、重新探测和确认状态操作

#### Scenario: 管理员提交模型表单
- **WHEN** 管理员提交创建或编辑表单
- **THEN** 页面显示同步探测进行中的不可重复提交状态，并在完成后展示文本与视觉分项结果及是否需要确认

### Requirement: 普通用户筛选可用模型

普通用户界面 SHALL 提供只读模型目录，并支持按 provider、tags 和 confirmed_capabilities 筛选；页面 SHALL 只展示后端返回的可用模型。

#### Scenario: 按能力筛选模型
- **WHEN** 普通用户选择视觉能力筛选
- **THEN** 页面请求并展示已启用、未软删除且 confirmed_capabilities 支持图片输入的模型

#### Scenario: 无可用模型
- **WHEN** 当前没有满足筛选条件的模型
- **THEN** 页面展示空状态和清除筛选操作，不展示管理员内部错误或敏感字段

### Requirement: 提供模型模块公开能力端口

系统 SHALL 提供不依赖 HTTP、ORM 响应或 presentation/application 层的 `PublicModelsCapability`，供未来 Agents 和 execution 通过 `modules.shared` 查询模型摘要并校验 enabled、软删除和确认能力。

#### Scenario: 发布前检查模型
- **WHEN** 未来 Agent 发布流程通过公开能力校验模型
- **THEN** 公开能力返回模型当前状态和所需能力是否已确认，禁用、软删除或能力不足时校验失败

#### Scenario: 执行前检查模型
- **WHEN** 未来 execution 在开始新请求前通过公开能力校验模型
- **THEN** 公开能力读取当前数据库状态而非旧快照，并拒绝当前不可用模型
