# LIUL-4 浏览器与部署补验（2026-12-23）

结论：本轮浏览器补验通过；完整项目仍不通过，LIUL-5 验证码字符集缺陷尚未修复。不重复分派，不等待修复，不进入代码审查。

## 真实浏览器结果

`npm install --prefix qa/browser-tools --no-audit --no-fund playwright` 安装成功，Playwright 1.66.1。默认期待的 Chromium 1260 不在缓存；指定本机已有的 Chromium headless shell 1228 后成功执行。本轮全程连接真实后端、PostgreSQL 和 Redis，无接口模拟。验证码答案从专用 Redis 的真实挑战读取，未改写生成逻辑。

`node qa/browser_acceptance.cjs`：19 项检查全部通过，见 browser-results.json、browser-run.log：

- 未登录访问 result 转 login；空账号校验；错误密码显示统一反馈且不建立会话。
- 密码掩码、回车提交正确账号登录；结果页展示账号；页面刷新恢复；已登录访问 login 自动跳结果页。
- 开发快速登录成功；退出跳登录，重带退出前 Cookie 请求 me 返回 401，result 路由拒绝访问。
- 验证码刷新更换图片。
- 实际停止 Redis 容器时：退出显示失败且保留结果页；刷新会话显示故障重试；验证码刷新显示故障。重启 Redis 后可重试恢复。
- 375×1000 与 1440×1000 下 document.scrollWidth 分别等于 375/1440，表单输入和按钮在视口内，浮动控件与其不重叠。已人工查看两张截图，手机单栏、桌面双栏正常。
- 浮动控件显示“暂未配置”；生产构建页面不存在快速登录按钮；无未捕获 pageerror。

生产验证使用 `cd frontend && npm run build && npm exec vite preview -- --host localhost --port 4173`，连接真实 API；开发模式使用 5173。

## 部署实测

LIUL-6 当前 in_review；requirements.lock 宿主 editable 路径已移除，README 代码围栏已修正。本轮 `docker build -t smarteducation-qa-backend backend` 成功，包含 pip 安装层的缓存命中，不能当成全新无缓存安装证据。

`docker compose -p smarteducation-qa -f compose.yaml -f qa/compose.override.yaml up -d --build` 成功：完整 nginx/frontend/backend/PostgreSQL/Redis 容器启动；本轮沿用 QA 的 postgres:16-alpine 覆盖和专用端口，不是未经覆盖的默认 postgres:16。

容器内 `alembic upgrade head`、`python -m app.cli.seed_demo` 均退出 0。`curl http://localhost:8080/api/v1/ready` 返回 OK。

`node qa/compose_browser.cjs` 成功：浏览器经 8080 nginx 代理真实登录、刷新恢复、退出跳转；见 compose-browser-result.json 和 browser-compose-result.png。因此 LIUL-6 的绝对路径缺陷已有构建与运行回归证据。

剩余环境/范围限制：未重跑完全无缓存构建、未经覆盖的默认 postgres:16 镜像拉取、真实 HTTPS/Secure Cookie；两小时自然会话到期及上轮报告列出的其他低覆盖场景仍未补测。当前本地 Playwright 不再受浏览器控制服务 unavailable 阻碍。脚本中 Chromium executablePath 需按其他机器缓存版本调整。

LIUL-5 在本轮检查时仍 todo，源代码仍包含全部大写字母数字。未重新等待或重复创建任务。

## 证据与复现

宿主服务配置与迁移步骤沿用 qa/reproduce.sh。启动真实后端到 8000、Vite 到 5173、生产 preview 到 4173 后运行 `node qa/browser_acceptance.cjs`。此脚本会短暂停止专用 QA Redis，勿对共用环境执行。

完整 Compose 启动后执行容器迁移和种子，再运行 `node qa/compose_browser.cjs`。脚本及 JSON、日志、截图打包随评论交付。临时服务和专用容器测试完停止，数据卷保留。主任务保持 in_progress，等待 LIUL-5 修复回归后由产品负责人评估审查与人工验收。
