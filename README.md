# Smart Education 登录页

## Docker 开发启动

先准备宿主环境变量文件并启动服务：

```sh
cp .env.example .env
docker compose -f compose.yaml -f compose.dev.yaml up --build
```

首次启动后，在另一个终端执行数据库迁移和演示账号种子：

```sh
docker compose -f compose.yaml -f compose.dev.yaml run --rm backend alembic upgrade head
docker compose -f compose.yaml -f compose.dev.yaml run --rm backend python -m app.cli.seed_demo
```

打开 <http://localhost:8080/login>。演示账号由 `.env` 中的 `DEMO_USERNAME` 和 `DEMO_PASSWORD` 配置。后端 API 前缀为 `/api/v1`，会话使用 HttpOnly Cookie。

`compose.dev.yaml` 仅将 PostgreSQL 和 Redis 发布到宿主机，适合需要从宿主环境访问数据库或 Redis 的开发场景。默认 Compose 使用 `postgres:16`、`redis:7-alpine` 和前端开发快速登录配置。

## 宿主开发

先启动依赖服务并准备环境变量：

```sh
docker compose -f compose.yaml -f compose.dev.yaml up -d db redis
cp .env.example .env
```

然后分别启动后端和前端：

```sh
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.lock
uvicorn app.main:app --reload --port 8000
```

```sh
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

宿主后端使用 `DATABASE_URL=postgresql+asyncpg://smart:smart@127.0.0.1:5432/smart_education` 和 `REDIS_URL=redis://127.0.0.1:6379/0`；宿主前端使用 `PUBLIC_ORIGIN=http://localhost:5173`，Vite 代理指向 `127.0.0.1:8000`。迁移和种子命令仍从 `backend` 目录执行：

```sh
alembic upgrade head
python -m app.cli.seed_demo
```

生产环境必须使用 HTTPS，关闭 `ENABLE_QUICK_LOGIN` 和 `SEED_DEMO_USER`，并设置独立的演示账号凭据。
