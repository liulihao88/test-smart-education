# 组件库接入增量回归（2026-12-23）

结论：此次增量回归通过，未发现阻断问题；LIUL-5 修复已落地并通过回归，可由产品负责人安排代码审查。未修改业务代码。本结论不等于人工验收或所有生产部署条件已验证。

## 构建与检查

`cd frontend && npm run typecheck && npm run lint && npm run build` 全部退出 0，生产构建耗时 6.24s。产物入口 JS 1691.51 kB（gzip 556.38 kB），有超过 500 kB 的 chunk 警告；相对原先入口约 154 kB 明显增大，建议审查阶段评估组件库全量注册的依赖体积与拆包。这是性能观察，不是构建失败；本轮未测慢网首屏时间。

`cd backend && .venv/bin/python -m pytest -q`：10 passed in 0.65s，含新增字符集回归；pytest_asyncio 配置弃用警告仍在。

## 浏览器真实联调

生产产物通过 `npm exec vite preview -- --host localhost --port 5173` 提供服务，经 `/api/v1` 代理连接真实 FastAPI、PostgreSQL 16 Alpine、Redis 7。环境变量与 qa/reproduce.sh 一致。

`node qa/incremental.cjs` 成功，结果在 incremental-results.json：

- 入口及真实验证码加载正常，无未捕获 pageerror。
- 1440×1000 与 375×1000 下 document.scrollWidth 分别等于 1440/375，输入与按钮保持视口内。人工检查最新截图，双栏/单栏、品牌、原生表单与浮动工具条视觉正常，未见全局主题覆盖导致的排版破坏。
- 点击翻译控件可显示组件库 $toast“暂未配置”，截图为 incremental-toast.png。
- 生产产物隐藏快速登录入口。
- 使用真实随机验证码和演示账号登录进入结果页，刷新恢复用户，退出返回登录页。
- 控制台记录两条资源 401，response 监听确认均为 `/api/v1/auth/me`，对应首次未登录和退出后的会话检查；没有组件注册、主题、CSS、模块入口异常。不是“控制台零 error”。

已附 375/1440 布局、toast、结果页截图。验证码答案仅从专用 Redis 读取作为测试输入，无模拟接口或固定答案改写。

## LIUL-5

状态 in_review，代码已有 CAPTCHA_ALPHABET 排除 0/O/1/I。通过真实 captcha API 连续获取 15 个挑战并读取 Redis 验证答案均为四位、无排除字符，见 incremental-charset.json；新增后端单测随 10 项 pytest 一并通过。未重复创建或分派任务。

## 沿用证据与剩余项

沿用前两轮 API 生命周期/自然 120 秒到期、并发消费、限流、错误登录、退出撤销、故障反馈、开发快速登录与生产接口禁用、Docker/nginx 闭环证据，本轮仅补测组件库变化及字符集修复。

本轮验证的是宿主生产 bundle preview + 真实后端；未重建此次前端的 Docker 镜像。此前 LIUL-6 的镜像/Compose 回归使用缓存及 postgres:16-alpine 覆盖，不能等同无缓存默认部署。未经覆盖 postgres:16 拉取、无缓存构建、真实 HTTPS/Secure Cookie、两小时自然会话到期、慢网性能及人工验收仍未验证。不存在需要本轮重复分派的已知阻断缺陷；代码审查和人工验收尚待负责人安排。

测试完成后临时进程及 QA 数据库/Redis 容器停止，测试卷保留。
