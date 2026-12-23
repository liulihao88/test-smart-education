# 项目目录与开发分工 v1

## 目标目录

```text
frontend/
  src/
    api/auth.ts              # 契约类型、请求、code 分流
    auth/session.ts          # 内存用户与 me 恢复
    router/index.ts          # /login、/result 路由守卫
    views/LoginView.vue
    views/ResultView.vue
    components/BrandPanel.vue
    assets/                  # 本地插画与图标
  .env.example
  Dockerfile
  nginx.conf
  package.json
  package-lock.json
backend/
  app/
    main.py
    api/auth.py
    core/config.py
    core/errors.py
    services/auth.py
    services/captcha.py
    models/user.py
    schemas/auth.py
    db.py
    cli/seed_demo.py
  migrations/
  tests/
  pyproject.toml             # 配套锁文件
  Dockerfile
compose.yaml
compose.dev.yaml
.env.example
README.md
PRD.md
ARCHITECTURE.md
DATABASE.md
API_SPEC.md
PROJECT_STRUCTURE.md
```

## 可直接分派的任务

前端工程师：实现原型品牌双栏、375px 单栏和浮动控件提示；按 API_SPEC.md 编写类型与 API 客户端、验证码刷新/loading/重试、常规与开发快速登录、结果页、me 恢复、路由守卫和退出。负责前端锁文件、Dockerfile/Nginx、Vite 代理及前端环境示例。验收：类型检查/build 通过；真实后端完成登录、刷新、退出；422/400/401/429/503 可理解提示；非开发构建无快速入口；1440px/375px 布局可用。

后端工程师：实现 5 个 auth 端点和 health/ready、统一异常、Origin 校验、验证码原子生命周期、会话撤销、限流；完成用户迁移/幂等种子、依赖锁定、后端 Dockerfile。负责根 Compose、开发 override、根环境示例和 README 整体启动步骤，协调前端提供构建参数。验收：空库迁移及重复 seed 不覆盖；API 字段与 HTTP/code 一致；验证码过期/刷新/重用/并发最多消费一次；凭据失败不建会话；退出立即撤销；test/production quick-login 404；生产错误开关启动失败。

QA：API 集成测试覆盖上述边界，检查 Cookie 属性、Origin 拒绝、验证码答案不泄漏和账号枚举统一提示；浏览器验证常规/快速登录→结果→刷新→退出闭环、网络恢复和多标签页验证码刷新。执行全新环境 README 启动、ready、重启数据持久性，记录截图与结果。前后端各自先完成相关验证，QA 统一验收，不能用 mock 登录代替联调。

Code Reviewer：核对契约、配置边界和测试证据；失败退回对应负责人。产品经理负责派工和最终人工验收。保持当前主问题 in_progress，架构部分完成不代表整项登录交付完成。

## 开工与变更规则

需求四项答案已落实，API v1 可供负责人分派前后端按同一契约实施。不存在待用户补充的开工阻塞。实施中如改变字段、Cookie 或错误码，先由架构同步契约，再同步两端及 QA；不允许自行发散业务范围。
