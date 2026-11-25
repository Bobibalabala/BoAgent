## 1. 生成文件名逻辑

- [x] 1.1 更新 `GeneratedAssetService`，使用项目 UTC 时钟构造带秒级时间和递增序号的文件名，并保留 MIME 类型对应扩展名。
- [x] 1.2 增加服务测试，覆盖 UTC 格式、PNG/JPEG/WebP 扩展名、同秒序号递增及新秒序号重置。

## 2. 规范与验证

- [x] 2.1 按实现结果同步维护 `generated-image-download` 能力规范，验证 OpenSpec 变更产物。
- [x] 2.2 运行后端导入检查及相关测试。
