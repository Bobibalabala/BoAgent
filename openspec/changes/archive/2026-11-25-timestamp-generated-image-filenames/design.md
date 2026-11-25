## Context

生成资产服务当前按 MIME 类型把图片命名为固定的 `generated.png`、`generated.jpg` 或 `generated.webp`。项目已有 `boagent.core.common.clock.now()`，返回 UTC datetime；资产元数据中的 filename 被对话 block、历史记录和下载响应复用。对象存储 key 使用独立 asset ID，不依赖 filename。

## Goals / Non-Goals

**Goals:**

- 以 UTC 生成可读、可按时间排序的图片文件名。
- 同一秒内成功创建的图片获得不同的下载名。
- 保留基于验证后 MIME 类型的扩展名。
- 限定变更在生成资产命名和对应契约/测试。

**Non-Goals:**

- 修改对象存储 key、下载 API 或前端下载流程。
- 改名已保存的历史资产。
- 保证跨多个进程或服务器的全局序号协调。

## Decisions

- 使用 `boagent.core.common.clock.now()` 获取带 UTC 时区的当前时间，格式化为 `YYYY-MM-DD_HH-mm-ss`。复用项目时钟约定，避免本地时区歧义。
- 文件名采用 `image-YYYY-MM-DD_HH-mm-ss-SSS.<ext>`，其中 `SSS` 是同一服务实例在该秒内递增的三位序号，从 `001` 开始。序号超出三位时按自然位数继续增长，避免容量上限破坏唯一性。
- 序号状态由 `GeneratedAssetService` 实例持有，并在创建文件名时更新。生成资产服务在运行时被复用，因此可以区分该实例同一秒内的并发/连续调用；新秒开始时重置序号。
- 扩展名依据校验后的图片格式选择：PNG 为 `png`、JPEG 为 `jpg`、WebP 为 `webp`。filename 仍作为既有资产元数据传递给 UI 和下载流程。
- 不将 asset ID 拼入用户文件名：唯一性需求限定为单个运行服务实例内同一秒的生成，并且存储 key 已由 asset ID 保证唯一。跨进程同秒重名属于接受的限制，不增加共享存储协调。

## Risks / Trade-offs

- [多个服务实例或进程在同一秒生成时可能出现同名下载文件] → 序号按实例维护；若未来要求跨实例唯一，可扩展为加入 asset ID 或共享序号，而不影响对象存储 key。
- [并发创建可能争用序号状态] → 序号分配需在无 await 的短同步步骤中完成，确保单事件循环内更新原子执行。
- [同秒生成量超过 999 张会产生更长的序号] → 序号允许超过三位，不截断、不回绕。

## Migration Plan

不需要数据迁移。新创建图片使用新 filename；已保存的历史资产和下载名保持原样。回滚代码后，后续新图片恢复旧命名，既有资产不受影响。

## Open Questions

无。
