# published-agent-sessions 测试规范

## 测试策略

使用后端 pytest 异步测试验证 Session/Turn 应用服务、仓储约束、published SSE 生命周期和历史上下文；使用前端 Vitest 验证历史恢复、结构化 query/answer 渲染、工具调用详情与发送锁定。数据库测试使用项目 SQLite 测试配置；API 测试通过 FastAPI TestClient/异步客户端和可替换的 runtime fake，不调用真实模型供应商。

## 测试用例

### 测试：首次 published turn 创建 Session 和 Turn

```python
async def test_first_published_turn_creates_session_and_turn(client, published_agent):
    response = await client.post(
        f'/api/v1/agents/{published_agent.agent_id}/turn/stream',
        json={'message': '你好'},
    )

    events = await collect_sse(response)
    turn = await get_turn_from_database(events[0]['turn_id'])

    assert events[0]['session_id'] == turn.session_id
    assert turn.turn_index == 1
    assert turn.query == {'blocks': [{'type': 'text', 'text': '你好'}]}
```

**断言：**创建一个 owned Session、一个 running 后进入终态的 Turn，query 不产生 input_text 冗余字段。

### 测试：debug 不落库

```python
async def test_debug_turn_does_not_persist_session_or_turn(client, draft_agent, database):
    response = await client.post(
        f'/api/v1/agents/{draft_agent.agent_id}/turn/debug',
        json={'message': '调试'},
    )

    await collect_sse(response)

    assert await database.count('boagent_sessions') == 0
    assert await database.count('boagent_turns') == 0
```

**断言：**debug 只产生 SSE，不修改业务 Session/Turn。

### 测试：历史只加载 completed Turn

```python
async def test_context_excludes_failed_and_cancelled_turns(context_manager, session_with_turns):
    messages = context_manager.build_for_published(
        spec=session_with_turns.spec,
        history=session_with_turns.turns,
        query={'blocks': [{'type': 'text', 'text': '下一问'}]},
    )

    text = [message.content for message in messages]
    assert '已完成的问题' in text
    assert '失败的问题' not in text
    assert '取消的问题' not in text
```

**断言：**历史按 turn_index 排序，仅 completed Turn 进入模型上下文，当前 query 在最后。

### 测试：同 Session 禁止并发

```python
async def test_running_session_rejects_second_turn(client, owned_session, running_turn):
    response = await client.post(
        f'/api/v1/agents/{owned_session.agent_id}/turn/stream',
        json={'session_id': owned_session.session_id, 'message': '并发请求'},
    )

    assert response.status_code == 409
    assert response.json()['code'] == 'session_busy'
```

**断言：**第二个请求不会创建 Turn 或启动 runtime。

### 测试：客户端断开取消并保存部分 answer

```python
async def test_disconnect_cancels_runtime_and_persists_partial_answer(
    published_stream, turn_repository, runtime,
):
    await published_stream.disconnect()

    turn = await turn_repository.aget_by_id(published_stream.turn_id)
    assert runtime.cancelled is True
    assert turn.status == 'cancelled'
    assert turn.answer['blocks']
```

**断言：**运行被取消，已聚合文本/工具结果保留，终态为 cancelled。

### 测试：工具调用持久化并可序列化

```python
async def test_tool_calls_are_saved_in_answer(published_stream, turn_repository):
    await published_stream.run_with_tool(
        name='weather.get',
        arguments={'city': '北京'},
        result={'condition': '晴'},
        duration_ms=42,
    )

    turn = await turn_repository.aget_by_id(published_stream.turn_id)
    call = turn.answer['tool_calls'][0]
    assert call['name'] == 'weather.get'
    assert call['arguments'] == {'city': '北京'}
    assert call['result'] == {'condition': '晴'}
    assert call['status'] == 'completed'
    assert call['duration_ms'] == 42
```

**断言：**工具名称、参数、结果、状态、耗时和 call_id 可被前端读取。

## 测试配置

- 所有异步测试使用 `pytest-asyncio` 项目现有配置。
- 数据库测试必须使用异步 repository/UoW API，仓储不自行 commit。
- 运行时使用 fake `AgentRuntime`，覆盖 completed、failed、cancelled、tool result 和 usage 事件。
- 覆盖 owner 隔离、Agent 不匹配、软删除 Session、turn_id 幂等、turn_index 唯一性、published version 固定和空 tool_calls。
