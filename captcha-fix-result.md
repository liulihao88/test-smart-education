已修复验证码生成字符集：排除 `0/O/1/I`，保留四位安全随机生成与 120 秒有效期。改动位于 `backend/app/services/captcha.py`，未改 API 契约或前端。

验证通过：
- 后端 pytest：10 passed；新增完整候选字符集确定性检查，并检查接口验证码长度、字符范围和 Redis TTL。
- 真实 PostgreSQL/Redis + 当前后端：连续 24 次验证码请求均合法；刷新使旧图失效、新图登录成功、重用拒绝、错误答案消费、会话恢复及退出均通过。复验脚本为 `backend/tests/verify_captcha_live.py`，结果日志见附件。

本轮使用独立 Redis DB 5，临时后端及 QA 数据库/Redis 容器均已停止。提交人工验收，状态转为 in_review。
