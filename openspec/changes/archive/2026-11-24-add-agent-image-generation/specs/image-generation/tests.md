# 图片生成能力测试规范

## 测试策略

- 后端单元与模块测试使用仓库 SQLite/异步测试 fixture；所有供应商 HTTP 调用使用可控 mock transport，不调用真实模型、不产生费用。
- 图片样本使用仓库现有合法 PNG/JPEG/WebP fixture 或内存构造数据，覆盖损坏文件、超限字节和超限像素。
- 发布与执行测试通过真实 Service/Repository/Assembler 边界验证，供应商 adapter、S3 和 Redis 只在外部边界 mock。
- SSE 测试消费完整事件流并断言 `image` block 的顺序、file_id 和敏感字段缺失。
- 前端使用 Vitest + Testing Library 验证 Agent 模型角色选择、能力筛选和会话图片展示。
- 所有测试不得要求 API Key、真实 OpenAI-compatible 服务或 S3/MinIO 服务。

## 后端测试案例

### 生图模型探测成功：URL 返回

```python
@pytest.mark.asyncio
async def test_probe_image_generation_downloads_and_validates_url_result(
    image_model_service,
    fake_generation_transport,
    valid_png_bytes,
) -> None:
    fake_generation_transport.respond_with_url(
        'https://provider.example/generated.png',
        image_bytes=valid_png_bytes,
    )

    result = await image_model_service.probe_image_generation()

    assert result.status == 'supported'
    assert result.supported is True
    assert 'provider.example' not in str(result.model_dump())
```

### 生图模型探测成功：base64 返回

```python
@pytest.mark.asyncio
async def test_probe_image_generation_decodes_base64_result(
    image_model_service,
    fake_generation_transport,
    valid_png_base64,
) -> None:
    fake_generation_transport.respond_with_base64(valid_png_base64)

    result = await image_model_service.probe_image_generation()

    assert result.status == 'supported'
    assert result.supported is True
```

### 生图返回无效图片时不可确认

```python
@pytest.mark.asyncio
@pytest.mark.parametrize('payload', ['', 'not-base64', 'bm90LWltYWdl'])
async def test_probe_rejects_invalid_generation_payload(
    image_model_service,
    fake_generation_transport,
    payload: str,
) -> None:
    fake_generation_transport.respond_with_base64(payload)

    result = await image_model_service.probe_image_generation()

    assert result.status == 'error'
    assert result.supported is None
```

### 探测明确不支持和暂时失败的状态区分

```python
@pytest.mark.asyncio
async def test_probe_distinguishes_unsupported_from_transient_error(
    image_model_service,
    fake_generation_transport,
) -> None:
    fake_generation_transport.reject_generation(status_code=404)
    unsupported = await image_model_service.probe_image_generation()
    assert unsupported.status == 'unsupported'
    assert unsupported.supported is False

    fake_generation_transport.raise_timeout()
    failed = await image_model_service.probe_image_generation()
    assert failed.status == 'error'
    assert failed.supported is None
```

### 只能确认成功探测过的 image_generation 能力

```python
@pytest.mark.asyncio
async def test_confirm_rejects_unprobed_image_generation(
    model_service,
    stored_model_with_probe_error,
) -> None:
    with pytest.raises(ConflictError):
        await model_service.aconfirm(
            stored_model_with_probe_error.model_id,
            [{
                'name': 'image_generation',
                'input_modalities': ['text'],
                'output_modalities': ['image'],
            }],
            'user.admin',
            None,
        )
```

### 发布拒绝不可用生图模型

```python
@pytest.mark.asyncio
@pytest.mark.parametrize('state', ['disabled', 'deleted', 'unconfirmed'])
async def test_publish_rejects_unavailable_image_generation_model(
    agent_service,
    draft_agent_with_image_model,
    state: str,
) -> None:
    await set_model_state(draft_agent_with_image_model.image_model_id, state)

    with pytest.raises((ConflictError, NotFoundError)):
        await agent_service.apublish(draft_agent_with_image_model.agent_id)
```

### 只在配置生图角色时装配工具

```python
def test_assembler_adds_image_generation_tool_only_when_role_exists(
    assembler,
    chat_only_spec,
    spec_with_image_generation_role,
) -> None:
    without_tool = assembler.assemble(chat_only_spec)
    with_tool = assembler.assemble(spec_with_image_generation_role)

    assert 'image_generation' not in [tool.name for tool in without_tool.runtime.tools]
    assert [tool.name for tool in with_tool.runtime.tools].count('image_generation') == 1
```

### 生图资产和 Turn 引用不泄露远端内容

```python
@pytest.mark.asyncio
async def test_generated_image_is_stored_under_image_prefix_and_answer_uses_asset_id(
    scoped_image_tool,
    fake_storage,
    valid_png_bytes,
) -> None:
    fake_storage_generation_adapter.return_image(valid_png_bytes)

    result = await scoped_image_tool.arun(prompt='一座红色小屋')

    assert result.block['type'] == 'image'
    assert result.block['asset_id']
    assert 'object_key' not in result.block
    assert 'b64_json' not in str(result)
    assert 'https://' not in str(result)
    assert fake_storage.contains_prefix('boagent/images/')
```

### 执行前模型失效时禁止调用供应商

```python
@pytest.mark.asyncio
async def test_execution_rechecks_image_model_before_tool_assembly(
    execution_service,
    published_spec_with_image_role,
    disabled_image_model,
    fake_generation_transport,
) -> None:
    with pytest.raises(RuntimeConfigurationError):
        await execution_service.aassemble(published_spec_with_image_role)

    assert fake_generation_transport.request_count == 0
```

## 前端测试案例

### Agent 编辑器只列出已启用且已确认生图能力的模型

```typescript
it('filters image generation choices by confirmed capability', async () => {
  render(<AgentEditorPage />)
  await user.click(screen.getByRole('combobox', { name: '生图模型' }))

  expect(screen.getByRole('option', { name: 'Image Model' })).toBeInTheDocument()
  expect(screen.queryByRole('option', { name: 'Chat Only Model' })).not.toBeInTheDocument()
})
```

### 前端按 asset_id 请求受控图片内容

```typescript
it('renders generated image using the authenticated asset URL', () => {
  render(<TurnAnswer blocks={[
    { type: 'image', asset_id: 'asset.generated', filename: 'generated.png', mime_type: 'image/png' },
  ]} />)

  expect(screen.getByRole('img', { name: 'generated.png' })).toHaveAttribute(
    'src',
    expect.stringContaining('/image-assets/asset.generated/content'),
  )
})
```

## 测试配置与执行

- 后端：`cd backend && .venv/bin/python -m pytest tests/modules/models tests/modules/agents tests/modules/execution tests/modules/attachments tests/modules/sessions tests/core/aicore -m "not integration" -v --tb=short`
- 后端导入：仓库根目录运行 `backend/.venv/bin/python scripts/check_imports.py`。
- 前端：仓库根目录运行 `pnpm --filter web test -- --run`，并运行 `pnpm --filter web exec tsc --noEmit` 与 `pnpm --filter web build`。
- 上述示例中的 fixture 名称代表对应测试边界；实现任务需按仓库现有 fixture 和依赖注入方式落地为可运行用例，不得保留伪代码测试。
