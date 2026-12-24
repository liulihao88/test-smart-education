代理限流修复后，宿主 8080 登录入口在本机 Docker Desktop/Engine 29.5.3 不可用，阻断本地交付；此问题可独立于限流逻辑修复和验收。

复现：`docker compose -p test-smart-education -f compose.yaml -f compose.dev.yaml up -d --build` 成功；`curl --max-time 3 -v http://127.0.0.1:8080/login` 退出 7，连接拒绝。`docker inspect test-smart-education-frontend-1 --format '{{json .HostConfig.PortBindings}} {{json .NetworkSettings.Ports}}'` 得到声明 8080，但实际 `{"80/tcp":[]}`。compose ps 只有 80/tcp，没有宿主绑定。

实际拓扑：frontend 只加入 internal=true 的 proxy_backend 网络；backend .20、frontend .10。内部客户端访问 nginx 的验证码、登录、me、退出均 200，说明应用可用而宿主入口不可达。

建议由负责 Compose 的后端开发调整前端对外网络连接/端口可达配置，同时维持后端无对外端口、nginx→backend 走受信任 .10→.20 链路。不要通过宽泛信任所有代理解决。

验收：保持两源限流及伪造头回归通过；宿主 8080/login 实际加载，浏览器经 nginx 登录、刷新、退出闭环通过。当前测试使用默认 postgres:16 与 compose.dev.yaml（只发布 db/redis 端口），无 postgres 镜像覆盖。
