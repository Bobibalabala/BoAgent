## Why

Agent 生成图片目前统一命名为 `generated.<ext>`，不便于用户从下载文件名识别生成时间，也可能造成同一目录中名称重复。改用 UTC 时间戳并附加同秒序号，便于排序和区分图片，同时保留真实图片格式扩展名。

## What Changes

- 将 Agent 生成图片下载名改为 `image-YYYY-MM-DD_HH-mm-ss-SSS.<ext>`，时间使用 UTC，`SSS` 为同一秒内的递增序号。
- 确保同一秒生成多张图片时文件名唯一；扩展名继续根据图片实际 MIME 类型确定。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `generated-image-download`: 定义生成图片的时间戳下载文件名及唯一性要求。

## Impact

- 影响 `backend/boagent/modules/execution/application/generated_asset_service.py` 中生成图片的资产文件名。
- 下载 API、持久化资产元数据及前端下载流程继续使用现有 filename 字段，无 API 结构变化。
- 需要更新后端资产服务测试和 `generated-image-download` OpenSpec 规范。
