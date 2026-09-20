## 1. 锁定前端依赖版本

- [x] 1.1 修改 frontend/apps/web/package.json，移除所有核心依赖的 ^ 和 ~ 版本前缀
- [x] 1.2 运行 pnpm install 重新生成 pnpm-lock.yaml
- [x] 1.3 验证 package.json 中所有依赖使用精确版本号

## 2. 创建前端配置文档

- [x] 2.1 创建 docs/frontend-setup.md，包含环境搭建步骤、依赖说明、常见问题
- [x] 2.2 创建 docs/tailwind-v4.md，包含 Tailwind v4 特性、PostCSS 配置说明、常见错误排查
- [x] 2.3 在 CLAUDE.md 的「代码规范」章节后添加「前端配置检查」段落，强制 AI 助手操作前端前先读这两份文档

## 3. 启动脚本端口检查

- [x] 3.1 在 scripts/boagent.sh 中添加 check_port 函数，使用 lsof 检测端口占用
- [x] 3.2 在启动后端服务前调用 check_port 检查 BACKEND_PORT
- [x] 3.3 在启动前端服务前调用 check_port 检查 FRONTEND_PORT
- [x] 3.4 端口被占用时输出错误信息，包含 PID 和清理命令（lsof -ti:端口 | xargs kill）

## 4. 环境配置统一管理

- [x] 4.1 创建 .env.example 模板文件，包含 BACKEND_PORT、FRONTEND_PORT、LOG_LEVEL
- [x] 4.2 修改 scripts/boagent.sh，添加 .env 文件读取逻辑（export $(grep -v '^#' .env | xargs)）
- [x] 4.3 保留脚本默认值（后端 8888，前端 7777），确保无 .env 时可运行
- [x] 4.4 验证 .gitignore 已包含 .env，防止误提交

## 5. 验证与测试

- [x] 5.1 测试无 .env 文件时启动脚本使用默认端口
- [x] 5.2 测试创建 .env 文件后启动脚本读取自定义端口
- [x] 5.3 测试端口被占用时显示正确的错误提示和清理命令
- [x] 5.4 测试前端构建在锁定依赖版本后仍正常工作
