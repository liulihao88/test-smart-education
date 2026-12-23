<script setup lang="ts">
import { ref, onMounted, onUnmounted } from "vue";
import { useRouter } from "vue-router";
import {
  captcha,
  login,
  quick,
  describe,
  ApiError,
  type Captcha,
} from "../api/auth";
import { restore, session, failure } from "../auth/session";
const username = ref(""),
  password = ref(""),
  code = ref(""),
  error = ref(""),
  imageError = ref("");
const image = ref<Captcha>(),
  loading = ref(false),
  busy = ref(false),
  wait = ref(0);
const router = useRouter();
let timer: number;
function limited(e: unknown) {
  if (!(e instanceof ApiError && e.code === "RATE_LIMITED")) return false;
  wait.value = e.retry;
  timer = window.setInterval(() => {
    if (--wait.value === 0) {
      clearInterval(timer);
      refresh();
    }
  }, 1000);
  return true;
}
onUnmounted(() => clearInterval(timer));
async function refresh() {
  if (loading.value || wait.value) return;
  loading.value = true;
  image.value = undefined;
  code.value = imageError.value = "";
  try {
    const result = await captcha();
    if (
      !result.captcha_id ||
      !result.image_data_url?.startsWith("data:image/png;base64,")
    )
      throw new Error();
    image.value = result;
  } catch (e) {
    imageError.value = describe(e);
    limited(e);
  } finally {
    loading.value = false;
  }
}
onMounted(refresh);
async function submit(debug = false) {
  if (busy.value || loading.value || wait.value) return;
  const name = username.value.trim(),
    answer = code.value.trim();
  error.value = "";
  if (!debug) {
    if (!/^[A-Za-z0-9_]{3,32}$/.test(name))
      return (error.value = "账号需为 3–32 位字母、数字或下划线");
    if (!password.value || [...password.value].length > 128)
      return (error.value = "请输入 1–128 位密码");
    if (!image.value) return (error.value = "请点击重试获取验证码");
    if (!/^[A-Za-z0-9]{4}$/.test(answer))
      return (error.value = "请输入 4 位字母或数字验证码");
  }
  busy.value = true;
  try {
    if (debug && quick) await quick();
    else if (image.value)
      await login({
        username: name,
        password: password.value,
        captcha_id: image.value.captcha_id,
        captcha_code: answer.toUpperCase(),
      });
    else return;
    await router.replace("/result");
  } catch (e) {
    if (!(e instanceof ApiError)) {
      await restore();
      if (failure.value) return;
      if (session.value) {
        await router.replace("/result");
        return;
      }
    }
    error.value = describe(e);
    code.value = "";
    image.value = undefined;
    if (!limited(e)) await refresh();
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <form @submit.prevent="submit()">
    <h1>欢迎回来</h1>
    <p>登录智慧教育，继续你的教学任务</p>
    <label
      >账号<input
        v-model="username"
        autocomplete="username"
        placeholder="请输入教师账号"
        :disabled="busy"
    /></label>
    <label
      >密码<input
        v-model="password"
        type="password"
        autocomplete="current-password"
        placeholder="请输入登录密码"
        :disabled="busy"
    /></label>
    <label for="code">验证码</label>
    <div class="challenge">
      <input
        id="code"
        v-model="code"
        autocomplete="off"
        placeholder="请输入验证码"
        :disabled="busy || !image"
      />
      <button
        type="button"
        title="刷新验证码"
        :disabled="busy || loading || !!wait"
        @click="
          error = '';
          refresh();
        "
      >
        <img
          v-if="image"
          :src="image.image_data_url"
          alt="图形验证码"
          @error="
            image = undefined;
            imageError = '图片加载失败，请重试';
          "
        /><template v-else>{{
          wait ? `${wait} 秒` : loading ? "加载中…" : "重试"
        }}</template>
      </button>
    </div>
    <div role="alert">{{ error || imageError }}</div>
    <button class="primary" :disabled="busy || loading || !!wait">
      {{ busy ? "登录中…" : "登录" }}
    </button>
    <button
      v-if="quick"
      class="quick"
      type="button"
      :disabled="busy || loading || !!wait"
      @click="submit(true)"
    >
      快速登录（快速调试，上线前移除）
    </button>
    <footer>账号由学校统一分配，如遇登录问题请联系管理员</footer>
  </form>
</template>
