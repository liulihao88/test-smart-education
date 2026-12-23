# 登录 API 契约 v1

## 公共格式与认证

前缀 `/api/v1`，JSON，snake_case，时间为 UTC RFC3339。成功均 HTTP 200：
`{"code":"OK","message":"成功","data":{},"request_id":"uuid"}`。
错误同结构，data=null，code 见下表。所有异常含框架校验/未知异常统一封装，不暴露栈。响应含 X-Request-ID（与 body 一致）、Cache-Control: no-store。

User 固定 `{id: UUID字符串, username: string, display_name: string, role: "teacher"}`。
浏览器请求 credentials=include；Cookie 服务端会话，不返回 token、不使用 localStorage。`se_session`：HttpOnly、SameSite=Lax、Path=/、Max-Age=7200、无 Domain；production Secure=true，本地 HTTP development/test 为 false。验证码匿名 Cookie `se_captcha_client` 同属性，Max-Age=86400。

所有 POST 必须 Origin 精确匹配 PUBLIC_ORIGIN，缺失也返回 403；GET 无需 Origin。额外字段、类型/格式/缺失错误均 422。校验顺序：环境路由开关→Origin→结构→限流→业务；非开发 quick-login 始终 404。仅信任配置的反向代理提供客户端 IP。

## 端点

|方法及路径|请求|200 data|
|---|---|---|
|GET /auth/captcha|无参数，自动带匿名 Cookie|`{captcha_id:string,image_data_url:string,expires_in:120}`|
|POST /auth/login|`{username:string,password:string,captcha_id:string,captcha_code:string}`|`{user:User,expires_at:string}`，设置会话 Cookie|
|GET /auth/me|会话 Cookie|`{user:User,expires_at:string}`|
|POST /auth/logout|无 body|null，撤销当前会话，清 Cookie|
|POST /auth/quick-login|无 body|与 login 相同|
|GET /health|无|`{status:"ok"}`，仅进程存活|
|GET /ready|无|`{status:"ready"}`，检查 PostgreSQL/Redis，否则 503|

image_data_url 为 PNG base64 data URL，不返回答案；验证码图不使用固定测试答案。ID 字符串长度 1–128。

## 验证码与登录状态机

1. 首次 captcha 请求设匿名 Cookie；同一浏览器后续获取原子替换旧挑战，120s 后失效。前端串行加载图，禁用重叠刷新；同浏览器其他标签页刷新也会使旧图失效。
2. username trim 后匹配 `^[A-Za-z0-9_]{3,32}$`；password 不 trim，1–128 字符；captcha_code trim 后转 ASCII 大写，匹配 `^[A-Z0-9]{4}$`。前后端规则一致。
3. login 原子读取并消费与匿名 Cookie、captcha_id 匹配的挑战。无 Cookie、过期、重用、ID 不匹配均 CAPTCHA_EXPIRED；ID 不匹配不删除当前新挑战。匹配但答案错误为 CAPTCHA_INVALID，挑战已消费。结构/Origin/限流失败不消费。
4. 验证码通过再验证用户。不存在/停用/密码错误统一 AUTH_INVALID_CREDENTIALS；挑战已消费。成功新建两小时绝对会话，撤销请求携带的旧会话。无滑动续期，无刷新令牌。
5. me 检查会话及用户启用状态，失效统一 AUTH_UNAUTHENTICATED 并清 Cookie。进入 `/result` 及应用刷新先调用 me；401 清内存用户、replace `/login`。登录页检测已登录则 replace `/result`。503/网络故障显示重试，不当作未登录。
6. logout 幂等，无会话也成功；Redis 故障返回 503，前端提示退出失败可重试，不能宣称已撤销。成功后清内存用户、replace `/login`。
7. 登录失败清验证码输入并取新图。网络超时结果未知，先 me 确认是否成功；若未登录重新取图，不自动重放 login。按钮 loading 时禁止重复提交。

## 快速登录

仅 APP_ENV=development 且 ENABLE_QUICK_LOGIN=true 注册端点；其他情况 404。前端仅 import.meta.env.DEV 且 VITE_ENABLE_QUICK_LOGIN=true 显示。后端独立判断，不信任前端开关。不接收用户名参数，仅登录 DEMO_USERNAME 对应启用的 teacher 测试账号；无需验证码，缺少该账号返回 503 DEMO_USER_UNAVAILABLE；会话行为同 login。production 配置快速登录或种子 true 时拒绝启动。

## 错误码

|HTTP|code|message / 前端处理|
|---|---|---|
|422|VALIDATION_ERROR|输入格式不正确；修正字段|
|400|CAPTCHA_INVALID|验证码错误，请重新获取|
|400|CAPTCHA_EXPIRED|验证码已失效，请重新获取|
|401|AUTH_INVALID_CREDENTIALS|账号或密码错误；重取验证码|
|401|AUTH_UNAUTHENTICATED|请重新登录；路由守卫回登录页|
|403|ORIGIN_FORBIDDEN|请求来源不允许|
|404|NOT_FOUND|接口不存在|
|429|RATE_LIMITED|请求过于频繁，请稍后重试；Retry-After 为剩余秒数|
|503|DEMO_USER_UNAVAILABLE|测试账号未初始化|
|503|SERVICE_UNAVAILABLE|服务暂不可用，请重试|
|500|INTERNAL_ERROR|服务异常，请稍后重试|

凭据错误 401 与会话失效 401 必须按 code 区分，不让全局拦截器吞掉登录错误。固定窗口限流数值见 DATABASE.md。429 冷却后重取图。
