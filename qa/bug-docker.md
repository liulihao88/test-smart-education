Docker 后端构建配方无法在干净环境安装当前依赖锁；启动说明代码块也有错配。此问题独立影响部署，可单独修复和验证。

复现：`backend/requirements.lock:2` 是 `-e /Users/liulihao/testProject/test-smart-education/backend`。Dockerfile 在 WORKDIR=/app 仅 COPY requirements.lock 后执行 pip install -r requirements.lock，容器没有该宿主路径，因此镜像即使拉取成功也无法完成此安装步骤。

本轮 docker build 停在基础镜像元数据拉取并报 DeadlineExceeded，因此这里是静态确定的安装路径缺陷，尚无完整 Docker pip 失败日志。默认 compose 同时受 postgres:16 拉取阻碍；已用缓存 postgres:16-alpine 和宿主 Python 成功做真实 API 联调，不能将其当成默认 Docker 验收通过。

建议：生成可移植的依赖锁，移除宿主 editable 路径，按 Dockerfile 构建上下文安装应用。修正 README 首节嵌套/错配的代码围栏，明确迁移、种子、compose.dev.yaml 和宿主环境变量。验收：干净 Docker build 成功、compose 启动、迁移和种子成功、/ready 与登录成功。修复归属后端开发（负责部署与 README）。
