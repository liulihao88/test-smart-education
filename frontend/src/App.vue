<script setup lang="ts">
import { Languages, Shirt, WholeWord } from "lucide-vue-next";
import { ElMessage } from "element-plus";
import "element-plus/es/components/message/style/css";
import BrandPanel from "./components/BrandPanel.vue";
import { checking, failure } from "./auth/session";
const retry = () => location.reload();
const notify = () => ElMessage.info({ message: "暂未配置", grouping: true });
</script>
<template>
  <main>
    <BrandPanel />
    <section>
      <div v-if="failure" role="alert">
        {{ failure }}<button class="primary" @click="retry">重试</button>
      </div>
      <p v-else-if="checking" role="status">正在确认登录状态…</p>
      <div v-show="!checking && !failure"><RouterView /></div>
    </section>
  </main>
  <aside>
    <button title="翻译" @click="notify"><Languages /></button>
    <div>
      <button title="输入设置" @click="notify"><WholeWord /></button
      ><button title="语言" @click="notify">英</button
      ><button title="标点" @click="notify">；</button
      ><button title="主题" @click="notify"><Shirt /></button>
    </div>
  </aside>
</template>
