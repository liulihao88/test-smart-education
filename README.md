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

## 代理信任与限流 IP

Compose 为 Nginx 与 API 创建隔离的 `proxy_backend` 网络：Nginx 固定为 `172.30.0.10`，后端固定为 `172.30.0.20`；前端只加入代理网，后端通过代理网的固定地址连接，避免 Nginx 从共享默认网访问 API。后端 `TRUSTED_PROXY_IPS` 默认仅含 Nginx 地址，并保持 Uvicorn `--no-proxy-headers`。API 只在 TCP 直接对端属于该白名单时接受单值 `X-Real-IP`；其他连接按 TCP 对端计数。Nginx 将 `X-Real-IP` 和 `X-Forwarded-For` 覆写为它实际看到的 `$remote_addr`，不会追加或沿用客户端传入链。不要将后端端口发布到宿主机或外部网络；增加代理时，需同时收紧网络可达范围并显式配置其固定地址。

可复现代理限流检查（需要 Docker）：

```sh
# 两个不同源 IP 的临时容器连接到真实 Nginx；分别发送伪造转发头。
for spec in '172.30.0.35 198.51.100.10' '172.30.0.36 198.51.100.11'; do
  set -- $spec
  ip=$1 spoof=$2
  for i in $(seq 1 31); do
    docker run --rm --network test-smart-education_proxy_backend --ip "$ip" curlimages/curl:8.12.1 \
      -sS -o /dev/null -w '%{http_code}\n' \
      -H "X-Real-IP: $spoof" -H "X-Forwarded-For: $spoof, 203.0.113.99" \
      http://frontend/api/v1/auth/captcha
  done
done
```

实际结果：两个真实 TCP 客户端 `172.30.0.35`、`172.30.0.36` 各自得到 30 次 200、随后 1 次 429；两种伪造转发头均被 Nginx 覆写，未共享限流桶。公网客户端不能选择 `X-Real-IP`，Nginx 总会覆写为它实际看到的 `$remote_addr`。
可信代理边界也由 `backend/tests/test_auth.py::test_trusted_proxy_boundary_and_spoofing` 覆盖：未信任 TCP peer 的伪造头被忽略；固定 Nginx peer 的真实转发地址被采用。真实多客户端部署验证应从不同客户端连接到前端 Nginx，分别触发同一限流端点；不应通过外部自设转发头模拟客户端身份。
