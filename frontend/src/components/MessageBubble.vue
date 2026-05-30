<template>
  <div class="message" :class="message.role">
    <div class="avatar">
      <el-icon v-if="message.role === 'user'"><User /></el-icon>
      <el-icon v-else><Cpu /></el-icon>
    </div>
    <div class="bubble">
      <!-- 使用简单的 markdown 渲染 -->
      <div v-html="renderContent(message.content)"></div>
      <!-- 引用来源 -->
      <div class="sources" v-if="message.sources && message.sources.length > 0">
        <strong>📖 引用来源：</strong>
        <div v-for="(s, i) in message.sources" :key="i" style="margin-top: 4px">
          「{{ s.length > 150 ? s.slice(0, 150) + '...' : s }}」
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  message: {
    type: Object,
    required: true,
    validator: (m) => ['user', 'assistant'].includes(m.role),
  },
})

function renderContent(content) {
  if (!content) return ''
  // 简单的 markdown 渲染
  let html = content
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    // 代码块
    .replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>')
    // 行内代码
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    // 粗体
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    // 换行
    .replace(/\n/g, '<br>')
  return html
}
</script>
