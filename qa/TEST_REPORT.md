# LIUL-4 联调测试报告（2026-12-23）

结论：暂不通过完整验收。真实 API 核心闭环通过；发现两个独立缺陷，已交后端开发。浏览器控制服务不可用，页面及移动端必须补验。未修改业务代码。

## 环境与范围

依据 PRD/API_SPEC v1，使用真实 PostgreSQL 16 Alpine、Redis 7 与宿主 FastAPI，前端 Vite 经 `/api/v1` 代理连接后端。后端现有 `.venv` 已含依赖，`pip check` 显示 No broken requirements found；本轮没有重复安装。Alembic upgrade head、seed_demo 与 ready 均成功。演示账号 teacher_demo，密码来自项目开发示例配置。

默认 `docker compose -p smarteducation-qa up -d --build` 卡在 postgres:16 拉取；单独 `docker build -t smarteducation-qa-backend backend` 在 python:3.12-slim 元数据拉取时报 DeadlineExceeded。采用 `qa/compose.override.yaml` 使用缓存 postgres:16-alpine，端口 55432/56379，成功完成真实服务验证。不能据此宣称默认 Docker 启动通过。

## 通过

- `cd frontend && npm run typecheck && npm run lint && npm run build` 均通过（Vite 6.4.6）。
- `cd backend && .venv/bin/python -m pytest -q`：9 passed in 0.54s；有 pytest_asyncio fixture loop scope 配置弃用警告。这些单测使用 FakeDB/FakeRedis，仅为单元回归证据。
- `backend/.venv/bin/python qa/api_acceptance.py`：22 条检查全部通过（包含重复验证码获取检查），见 api_results.json / api_run.log。
- 真实 API：PNG 验证码/120 秒声明、旧图刷新失效、新图仍可使用、额外字段 422、Origin 缺失 403、账号与验证码 trim/大小写归一化、正常登录、验证码重用拒绝、错误验证码消费、错误密码统一 401、会话恢复、退出立即撤销、重复退出幂等、开发快速登录及其会话恢复。
- 等待真实 Redis TTL=120 秒自然到期（未删除或改写挑战），再登录返回 400 CAPTCHA_EXPIRED。
- 三个并发真实 login 请求：恰好一个 OK、两个 CAPTCHA_EXPIRED。连续请求触发 429 RATE_LIMITED，Retry-After 为正数。本轮 boundaries.log 记录为 15 秒。
- 正常登录 Cookie 检查 HttpOnly、SameSite=Lax、Max-Age=7200、无 Domain；主脚本每次检查 request_id 与响应头一致、Cache-Control=no-store。
- 生产配置另起真实后端（58001），不带 Origin 的 quick-login 请求仍优先返回 404 NOT_FOUND，见 production_quick.txt。
- 真实依赖连接故障：另起 test 后端（58002），仅将 Redis URL 指向未监听的本机端口，不替换接口或依赖对象。ready、captcha、logout 均 503 SERVICE_UNAVAILABLE，health 200。见 outage_results.json。
- `curl http://localhost:5173/api/v1/ready` 经前端代理返回 OK，确认代理连接真实后端。

## 失败与归属

1. LIUL-5：验证码字符集违反 PRD。真实请求生成 IM9C（含排除字符 I），源代码使用全部字母数字。复现和修复建议见 bug-captcha.md；交后端开发。
2. LIUL-6：requirements.lock 包含宿主绝对 editable 路径；Dockerfile 在复制应用前安装该锁，容器没有该路径。属于静态确定的构建配方缺陷，尚未跑到 pip 安装步骤，不能声称已取得 Docker pip 失败日志。同时 README 首节代码围栏错配，宿主模式配置说明不完整。复现和建议见 bug-docker.md；交后端开发。

两个缺陷可各自修改、验证，互不依赖，因此分别建任务；分派返回 queued。

## 未验证

- 浏览器工具首次调用返回 “The browser access host is unavailable”。本轮无法执行真实页面操作、截图及 375/1440px 布局测量；前端之前的页面自测未被当作本轮通过证据。
- 浏览器正常/错误登录、刷新恢复、退出后路由守卫、键盘与防重复提交、验证码图刷新、未知浮动控件反馈、服务故障重试、登录超时结果确认。
- 生产页面快速登录入口是否隐藏：源码使用 DEV 开关且生产构建成功，但产物仍保留条件模板文案，不能仅凭文本搜索证明隐藏，需浏览器验收。
- 默认完整 Compose 镜像构建及 nginx 部署闭环、真实 TLS 下 Secure Cookie。
- 两小时自然会话到期、真实停用/不存在账号、真实 PostgreSQL 故障与缺失演示账号。本轮仅相关单测覆盖，不能替代真实环境验收。

## 复现与收尾

`qa/reproduce.sh` 提供真实服务、迁移、种子、后端/前端启动和测试命令；先启动后端，再运行主脚本。边界脚本与主脚本应分在不同限流窗口运行。测试脚本从专用测试 Redis 读取当前随机答案作为夹具输入，未替换接口或写入固定答案。

生产边界：APP_ENV=production、PUBLIC_ORIGIN=https://school.example、ENABLE_QUICK_LOGIN=false、SEED_DEMO_USER=false，并使用同一数据库和 Redis URL；启动 uvicorn 到 58001 后执行 `curl -i -X POST http://127.0.0.1:58001/api/v1/auth/quick-login`。

故障场景：APP_ENV=test、PUBLIC_ORIGIN=http://localhost:5173、REDIS_URL=redis://127.0.0.1:56380/0，启动到 58002，分别请求 GET ready、GET auth/captcha、POST auth/logout（Origin=http://localhost:5173）、GET health。

本轮临时 API/Vite 进程已停止，专用数据库/Redis 容器已停止；未删除测试数据库卷。主任务保持 in_progress，等待缺陷修复、浏览器补验、代码审查及人工验收。
