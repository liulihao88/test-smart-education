<script setup lang="ts">
import { Sparkle, BookOpen, WandSparkles, Presentation } from "lucide-vue-next";
</script>
<template>
  <header>
    <div class="logo">
      <Sparkle fill="white" /><strong
        >智慧教育<small>SMART EDUCATION</small></strong
      >
    </div>
    <div class="intro">
      <small>AI TEACHING WORKSPACE</small>
      <h2>让每一次教学<br /><span>都有智慧相伴</span></h2>
      <p>
        从智能备课、AI 命题到学情分析，用一站式教学工作台，<br />把时间留给课堂，把从容留给老师。
      </p>
      <div class="tags">
        <span><BookOpen />智能备课</span><span><WandSparkles />AI 命题</span
        ><span><Presentation />学情分析</span>
      </div>
    </div>
  </header>
</template>
