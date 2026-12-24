# 代理限流独立回归（2026-12-23）

结论：代理限流修复回归通过；部署验收退回，新增 LIUL-7 宿主 8080 入口不可达，已交后端开发。未修改业务代码，不将内部网络 API 冒烟当作宿主浏览器入口通过。

## 构建与实际配置

首先运行 `docker compose -p smarteducation-qa -f compose.yaml -f qa/compose.override.yaml up -d --build`，前后端镜像均重建成功，但创建固定网段时与既存 `test-smart-education_proxy_backend` 的 172.30.0.0/24 冲突。没有改为宽泛可信地址或关闭隔离。

随后使用真实既存项目拓扑：`docker compose -p test-smart-education -f compose.yaml -f compose.dev.yaml up -d --build`，构建/启动成功。该次使用默认 postgres:16、redis:7-alpine，compose.dev.yaml 只发布 db/redis 宿主端口，没有 QA 的 Alpine 镜像覆盖；构建允许命中缓存，不是无缓存安装证明。现有数据库/Redis 用户数据沿用，未重置。

Docker inspect 实际核实：frontend 仅连接 internal=true 的 proxy_backend，IP 172.30.0.10；backend 连接代理网 .20 与 default 网络，无发布端口；TRUSTED_PROXY_IPS=172.30.0.10，Uvicorn --no-proxy-headers。nginx 覆写 X-Real-IP 和 X-Forwarded-For 为 remote_addr，代理到 .20。配置与地址匹配；隔离不代表有 Docker 管理权限的本机用户不能加入网络。

## 真实 TCP 来源验证

测试脚本 qa/proxy_tcp.py 在单个固定分钟窗口发 32 个请求，每次改变 X-Real-IP、X-Forwarded-For 和 Forwarded；若跨分钟则断言失败，不修改限流键。

命令模板：

```sh
docker run --rm --network test-smart-education_proxy_backend --ip 172.30.0.71 -e TARGET=http://172.30.0.10 -v "$PWD/qa/proxy_tcp.py:/test.py:ro" test-smart-education-backend python /test.py
```

分别以 .71 和 .72 真实 TCP 源连接 nginx：两者均前 30 次 200 OK，随后两次 429 RATE_LIMITED、Retry-After 为正。两者独立计数，每次换伪造头未能切桶。结果见 proxy-client-a.json / proxy-client-b.json。

将源改为 .73、TARGET 改为 http://172.30.0.20:8000，非信任 peer 直连后端：仍为 30 次 200、随后两次 429；伪造头不被用作计数身份，见 proxy-untrusted.json。所有测试使用相同真实应用与 Redis，没有模拟接口。

后端 `pytest -q`：11 passed in 0.71s，包含可信代理边界与伪造头单测。

## nginx 业务冒烟

临时测试客户端连接代理网 .74（另接 default 网络仅用于读取 Redis 测试挑战），执行 proxy_smoke.py。真实 nginx 下 captcha→login→me（模拟页面刷新时恢复）→logout 均为 200 OK。随机答案仅读取专用测试环境 Redis，不替换生成和消费逻辑。结果见 proxy-smoke.json。

此为 HTTP/Cookie API 冒烟，未执行本轮浏览器页面测试；宿主入口受以下缺陷阻断。早期浏览器证据不能覆盖本次网络配置变化。

## 失败：LIUL-7

`curl --max-time 3 -v http://127.0.0.1:8080/login` 连接拒绝、退出 7。Docker inspect 显示 HostConfig.PortBindings 声明 8080，但 NetworkSettings.Ports 为 {"80/tcp":[]}；compose ps 只有 80/tcp，未实际发布。

当前 Docker Desktop/Engine 29.5.3 下，frontend 仅加入 internal 网络时此问题可复现，内部 nginx 业务正常。建议为前端提供受控对外连接，同时保持 nginx→API 固定信任链、后端不发布端口；修复后重测宿主入口与多来源限流。已单独建 LIUL-7 交负责 Compose 的后端开发，返回 queued。

## 收尾与剩余

临时来源容器使用 --rm 已自动退出，临时 smoke 容器已停止。既存 test-smart-education 项目本轮重建后保持运行，未停掉其既有服务；QA 独立栈因网段冲突未启动。报告附件不包含完整 inspect 的环境凭据，仅交付脱敏拓扑。

主任务保持 in_progress；代理逻辑可供复审，但部署不通过，需先修复 LIUL-7 并补宿主 nginx 浏览器验收。真实 HTTPS、两小时自然会话过期、无缓存部署及慢网性能仍未验证。
