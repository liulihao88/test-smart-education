# 登录架构 v1

## 技术方案

Vue 3 + TypeScript + Vite + Element Plus + Vue Router；Python 3.12 + FastAPI；PostgreSQL 16 存用户，Redis 7 存验证码/会话/限流。Docker Compose 部署。API_SPEC.md 为前后端唯一契约；本轮无业务代码。

选择 HttpOnly Cookie 服务端会话，替代初稿候选 JWT 方案：退出可立即撤销，刷新调用 me 恢复，不引入 refresh token。单 teacher 角色，密码用成熟库 Argon2id，日志禁止包含密码、验证码、Cookie/令牌。统一异常封装及 request_id。依赖不可用返回 503，不降级放行认证。

浏览器同源 `/api/v1` → 开发 Vite 代理/生产 Nginx → FastAPI → 数据层。开发不依赖跨域 Cookie；生产 HTTPS、Secure Cookie、精确 Origin 检查防跨站 POST。代理仅接受可信转发头。不开放宽泛 CORS。

## 环境变量

|变量|约定|
|---|---|
|APP_ENV|development/test/production，默认 production，其他值拒绝启动|
|PUBLIC_ORIGIN|宿主开发 http://localhost:5173；容器本地 http://localhost:8080；生产 HTTPS 精确域名|
|DATABASE_URL|后端 PostgreSQL 连接串|
|REDIS_URL|后端 Redis 连接串|
|ENABLE_QUICK_LOGIN|默认 false，仅 development 可 true|
|SEED_DEMO_USER|默认 false，仅 development 可 true|
|DEMO_USERNAME|本地 teacher_demo|
|DEMO_PASSWORD|种子显式读取，至少 12 字符，无代码内默认值|
|VITE_API_BASE_URL|/api/v1|
|VITE_ENABLE_QUICK_LOGIN|默认 false，配合 Vite DEV 控制入口|

根 `.env.example` 和 frontend/.env.example 只放占位符，不提交真实 .env。数据库连接信息不得进入 VITE_*。生产若快速登录/种子为 true 或 PUBLIC_ORIGIN 非 HTTPS，拒绝启动。其他非开发环境 quick-login 返回 404，种子命令拒绝执行。

## 本地启动交付约定

以下命令由后续开发落实，并写入 README；当前未实现，未运行。

```sh
cp .env.example .env
# 编辑 .env：APP_ENV=development，PUBLIC_ORIGIN=http://localhost:8080
# 配置数据库连接、DEMO_PASSWORD、SEED_DEMO_USER=true
# 如需调试入口再显式开启前后端快速登录开关
docker compose build
docker compose up -d db redis
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend python -m app.cli.seed_demo
docker compose up -d backend frontend
# http://localhost:8080/login
docker compose down
```

Compose db/redis 使用健康检查；backend 等待依赖就绪；frontend 为 Nginx，代理 /api 至 backend:8000 并支持 SPA fallback，映射 8080。Vite 前端变量是构建时配置：本地 Docker 调试需显式 development 构建模式；默认生产构建绝不显示快速登录。README 写明切换后需重建镜像。PostgreSQL 使用持久卷，默认不公开 db/redis 端口。

宿主热更新开发另提供 compose.dev.yaml，仅把 db/redis 映射到 127.0.0.1；README 给出对应 DATABASE_URL/REDIS_URL。backend 目录创建 venv、安装锁定依赖、迁移/seed 后运行 `uvicorn app.main:app --reload --port 8000`；frontend 目录 `npm ci`、`npm run dev -- --host 127.0.0.1`。PUBLIC_ORIGIN 改 http://localhost:5173，浏览器统一使用 localhost；Vite /api 代理 http://127.0.0.1:8000 并保留 Set-Cookie。

生产由独立步骤执行迁移，不在每个 worker 启动时执行；禁用演示种子，HTTPS 反代，持久卷。Redis 重启会话丢失需重新登录可接受。
