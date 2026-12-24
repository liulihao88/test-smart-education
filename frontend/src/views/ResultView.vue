<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { session } from '../auth/session'
import { logout, describe } from '../api/auth'
const router = useRouter(),
  busy = ref(false),
  error = ref('')
async function exit() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await logout()
    session.value = null
    await router.replace('/login')
  } catch (e) {
    error.value = '退出失败：' + describe(e)
  } finally {
    busy.value = false
  }
}
console.log(`%c58 23行 frontend/ResultView.vue 3213213213`, 'background:#fff;color:red', 3213213213)
</script>
<template>
  <div v-if="session">
    <h1>登录成功</h1>
    <p>欢迎回23来，{{ session.user.display_name }}</p>
    <p>账号：{{ session.user.username }}</p>
    <p role="alert">{{ error }}</p>
    <button class="primary" :disabled="busy" @click="exit">
      {{ busy ? '退出中…' : '退出登录' }}
    </button>
  </div>
</template>
