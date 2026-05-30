<template>
  <div class="chat-area">
    <!-- 头部 -->
    <div class="chat-header" v-if="activeDoc">
      <span class="doc-title">
        <el-icon><Document /></el-icon>
        {{ activeDoc.filename }}
      </span>
      <el-button text type="primary" size="small" @click="$emit('clear-history')">
        <el-icon><Delete /></el-icon>
        清除对话
      </el-button>
    </div>

    <!-- 消息区 -->
    <div class="chat-messages" ref="msgContainer" v-if="activeDoc">
      <!-- 欢迎提示 -->
      <div class="chat-welcome" v-if="messages.length === 0">
        <el-icon class="welcome-icon"><ChatDotRound /></el-icon>
        <h3>开始提问</h3>
        <p>基于「{{ activeDoc.filename }}」的内容，提出你的问题</p>
      </div>

      <!-- 消息列表 -->
      <MessageBubble
        v-for="(msg, idx) in messages"
        :key="idx"
        :message="msg"
      />

      <!-- 加载中 -->
      <div v-if="loading" class="message assistant">
        <div class="avatar">
          <el-icon><Cpu /></el-icon>
        </div>
        <div class="bubble">
          <el-icon class="is-loading"><Loading /></el-icon>
          思考中...
        </div>
      </div>
    </div>

    <!-- 未选中文档 -->
    <div class="chat-welcome" v-if="!activeDoc">
      <el-icon class="welcome-icon"><FolderOpened /></el-icon>
      <h3>AI PDF 问答助手</h3>
      <p>选择左侧文档，或上传一个新 PDF 开始提问</p>
    </div>

    <!-- 输入框 -->
    <div class="chat-input-area" v-if="activeDoc">
      <div class="input-row">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="2"
          placeholder="输入你的问题，例如：这篇文档的主要内容是什么？"
          :disabled="loading"
          resize="none"
          @keydown.enter.exact.prevent="handleSend"
        />
        <el-button
          type="primary"
          :disabled="!inputText.trim() || loading"
          @click="handleSend"
          style="height: auto; padding: 0 20px"
        >
          <el-icon><Promotion /></el-icon>
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import MessageBubble from './MessageBubble.vue'

const props = defineProps({
  activeDoc: { type: Object, default: null },
  messages: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
})

const emit = defineEmits(['send', 'clear-history'])

const inputText = ref('')
const msgContainer = ref(null)

function handleSend() {
  const text = inputText.value.trim()
  if (!text || props.loading) return
  emit('send', text)
  inputText.value = ''
  scrollToBottom()
}

// 消息变化时自动滚动到底部
watch(
  () => props.messages.length,
  () => { nextTick(scrollToBottom) },
  { deep: true }
)

// 监听流式内容更新
watch(
  () => {
    if (props.messages.length > 0) {
      const last = props.messages[props.messages.length - 1]
      return last.content?.length || 0
    }
    return 0
  },
  () => { nextTick(scrollToBottom) }
)

function scrollToBottom() {
  if (msgContainer.value) {
    msgContainer.value.scrollTop = msgContainer.value.scrollHeight
  }
}
</script>
