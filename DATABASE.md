# 数据模型 v1

PostgreSQL 16，SQLAlchemy + Alembic 迁移。

## users

|字段|类型与约束|
|---|---|
|id|UUID 主键，应用生成|
|username|VARCHAR(32)，唯一、非空、大小写敏感，按 API 正则校验|
|display_name|VARCHAR(80) 非空|
|password_hash|TEXT 非空，成熟库 Argon2id 哈希|
|role|VARCHAR(16)，非空，默认 teacher，CHECK 仅 teacher|
|is_active|BOOLEAN 非空，默认 true|
|created_at / updated_at|TIMESTAMPTZ 非空，默认 now()，更新时应用维护 updated_at|

时间均 UTC。无独立权限表。不得返回 password_hash。测试种子只在 development 且 SEED_DEMO_USER=true 创建 teacher_demo/演示教师，密码从 DEMO_PASSWORD 显式读取；已有账号不覆盖。生产禁止种子。

## Redis 7

- `captcha:{client_id}`：challenge_id、answer，TTL 120s。刷新原子替换；消费原子比较 ID，匹配则取出并删除，错误答案也消费；ID 不匹配不删新挑战。并发只能消费一次。
- `session:{sha256(token)}`：user_id、expires_at，TTL 7200s。每次鉴权查用户启用状态。只保存令牌摘要，令牌由标准安全随机接口生成，不自行实现密码学。
- `rate:{operation}:{ip}:{minute}`：固定 60 秒窗口原子计数，窗口末过期；captcha 30/min、login 10/min、quick-login 10/min，超额 429。

client_id、challenge_id、session token 使用至少 32 字节安全随机量的 base64url 字符串。Redis 私网访问，不记录验证码或令牌。Redis 重启导致重新登录可接受，用户数据持久化不可丢失。
