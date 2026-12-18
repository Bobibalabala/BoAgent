# 图片编辑探测测试规范

## 测试策略

图片编辑探测使用 fake provider 隔离真实供应商请求，覆盖三层行为：

1. 输入构造：确认探测发送 512×512、非透明纯白 PNG，使用白转黑提示和单图编辑参数。
2. 结果校验：确认有效的 512×512 黑色图片通过，未变黑、尺寸错误、无效内容和不支持格式失败。
3. 生命周期和错误语义：确认 provider 在校验失败后关闭，明确不支持返回 `unsupported/false`，请求或内容错误返回 `error/null`。

真实供应商调用属于集成测试范围，不在单元测试中执行；模型管理文档必须提示探测可能产生图片编辑费用。

## 测试用例

### 1. 发送代表性探测图片

```python
@pytest.mark.asyncio
async def test_image_editing_probe_sends_512_white_png_and_black_prompt():
    result = await service._probe_image_editing(model)

    assert result['supported'] is True
    with Image.open(BytesIO(request.image)) as source:
        assert source.size == (512, 512)
        assert source.getpixel((0, 0)) == (255, 255, 255)
    assert request.mime_type == 'image/png'
    assert 'pure black' in request.prompt
```

断言：输入为 512×512 非透明白色 PNG，prompt 要求整图改黑，且请求为单图编辑。

### 2. 有效黑化结果通过

```python
@pytest.mark.asyncio
async def test_image_editing_probe_accepts_black_512_image():
    provider_returns_image(color='black', size=(512, 512))

    result = await service._probe_image_editing(model)

    assert result['status'] == 'supported'
    assert result['supported'] is True
```

断言：返回格式受支持、尺寸正确且平均亮度低于阈值时探测通过。

### 3. 未变化白图失败

```python
@pytest.mark.asyncio
async def test_image_editing_probe_rejects_unchanged_white_image():
    provider_returns_image(color='white', size=(512, 512))

    result = await service._probe_image_editing(model)

    assert result['status'] == 'error'
    assert result['supported'] is None
    assert 'not materially darkened' in result['error']
```

断言：接口虽返回有效图片，但没有产生明显编辑时不能判定为支持。

### 4. Provider 输出尺寸不固定但内容有效

```python
@pytest.mark.asyncio
async def test_image_editing_probe_accepts_provider_output_size():
    provider_returns_image(color='black', size=(1024, 1024))

    result = await service._probe_image_editing(model)

    assert result['status'] == 'supported'
    assert result['supported'] is True
```

断言：输入仍为 512×512，但 provider 将结果重采样为其它有效尺寸时，只要格式可解析且明显变黑，探测仍通过。

### 5. 无效图片失败并关闭 provider

```python
@pytest.mark.asyncio
async def test_image_editing_probe_closes_provider_after_invalid_result():
    provider_returns_bytes(b'not-an-image', mime_type='image/png')

    result = await service._probe_image_editing(model)

    assert result['status'] == 'error'
    assert provider.closed is True
```

断言：无效图片不能通过探测，且无论成功还是失败 provider 都必须关闭。

### 6. 明确不支持保持错误语义

```python
@pytest.mark.asyncio
async def test_image_editing_probe_preserves_unsupported_semantics():
    provider_raises(ImageProviderUnsupportedError('editing is unsupported'))

    result = await service._probe_image_editing(model)

    assert result['status'] == 'unsupported'
    assert result['supported'] is False
```

断言：明确不支持与响应校验错误保持区分。

## 测试配置

- 使用 `backend/.venv/bin/python -m pytest`。
- 单元测试使用 fake provider，不访问外部图片供应商。
- 后端全量验证使用：

```bash
backend/.venv/bin/python -m pytest backend/tests/ -m "not integration" -v --tb=short
```

- 导入检查使用：

```bash
backend/.venv/bin/python scripts/check_imports.py
```
