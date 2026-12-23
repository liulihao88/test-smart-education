真实联调发现验证码字符集违反 PRD v1 工程基线。独立影响验证码可读性，可单独修复和验证。

复现：启动真实 PostgreSQL/Redis/backend 后运行 `backend/.venv/bin/python qa/boundaries.py`，本轮输出 `FAIL captcha forbidden characters: IM9C`。`backend/app/services/captcha.py:8` 使用全部大写字母和数字。

预期：四位字符排除 0/O/1/I；实际出现 I。

建议：生成字符集排除四个字符，并增加字符集约束测试；保留随机生成及 120 秒生命周期。由后端开发修复。验收需重复真实 captcha 请求确认合法字符，并回归登录、刷新和消费。
