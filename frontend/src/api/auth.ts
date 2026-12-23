export interface Session {
  user: { id: string; username: string; display_name: string; role: "teacher" };
  expires_at: string;
}
export interface Captcha {
  captcha_id: string;
  image_data_url: string;
  expires_in: number;
}
export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public retry: number,
  ) {
    super(message);
  }
}
async function request<T>(
  path: string,
  method = "GET",
  body?: object,
): Promise<T> {
  const response = await fetch(
    `${import.meta.env.VITE_API_BASE_URL || "/api/v1"}/auth/${path}`,
    {
      method,
      credentials: "include",
      signal: AbortSignal.timeout(12000),
      headers: body ? { "Content-Type": "application/json" } : {},
      body: JSON.stringify(body),
    },
  );
  const { code, message, data } = await response.json();
  if (!response.ok || code !== "OK")
    throw new ApiError(
      code,
      message || "服务异常，请稍后重试",
      Math.max(1, Number(response.headers.get("Retry-After")) || 1),
    );
  if (path !== "logout" && !data) throw new Error("响应为空");
  return data;
}
export const describe = (e: unknown) =>
  e instanceof ApiError ? e.message : "连接失败，请重试";
export const me = () => request<Session>("me");
export const captcha = () => request<Captcha>("captcha");
export const login = (body: {
  username: string;
  password: string;
  captcha_id: string;
  captcha_code: string;
}) => request<Session>("login", "POST", body);
export const quick =
  import.meta.env.DEV &&
  import.meta.env.MODE === "development" &&
  import.meta.env.VITE_ENABLE_QUICK_LOGIN === "true"
    ? () => request<Session>("quick-login", "POST")
    : null;
export const logout = () => request<null>("logout", "POST");
