<template>
  <div class="app-layout">
    <Sidebar
      :docs="docs"
      :active-doc-id="activeDocId"
      :uploading="uploading"
      @select-doc="handleSelectDoc"
      @upload="handleUpload"
      @delete="handleDelete"
    />
    <ChatArea
      :active-doc="activeDoc"
      :messages="messages"
      :loading="asking"
      @send="handleAsk"
      @clear-history="handleClearHistory"
    />
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import Sidebar from './components/Sidebar.vue'
import ChatArea from './components/ChatArea.vue'
import { getDocList, uploadPdf, deleteDoc, askQuestion, clearChatHistory } from './api'

const docs = ref([])
const activeDocId = ref(null)
const messages = ref([])
const uploading = ref(false)
const asking = ref(false)

const activeDoc = computed(() => {
  return docs.value.find(d => d.id === activeDocId.value) || null
})

// 加载文档列表
async function loadDocs() {
  try {
    const res = await getDocList()
    docs.value = res.data.docs
  } catch (e) {
    ElMessage.error('获取文档列表失败')
  }
}

// 上传文件
async function handleUpload(file) {
  uploading.value = true
  try {
    const res = await uploadPdf(file)
    if (res.data.success) {
      ElMessage.success('上传成功，文档已解析就绪')
      await loadDocs()
      // 自动选中新上传的文档
      activeDocId.value = res.data.doc.id
    }
  } catch (e) {
    const detail = e.response?.data?.detail || '上传失败'
    ElMessage.error(detail)
  } finally {
    uploading.value = false
  }
}

// 选择文档
function handleSelectDoc(doc) {
  activeDocId.value = doc.id
  messages.value = []
}

// 删除文档
async function handleDelete(doc) {
  try {
    await ElMessageBox.confirm(`确定删除「${doc.filename}」吗？向量数据将一并删除。`, '确认删除', {
      type: 'warning',
    })
    await deleteDoc(doc.id)
    ElMessage.success('删除成功')
    if (activeDocId.value === doc.id) {
      activeDocId.value = null
      messages.value = []
    }
    await loadDocs()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 提问
async function handleAsk(question) {
  if (!activeDocId.value) {
    ElMessage.warning('请先选择一个文档')
    return
  }

  // 添加用户消息
  messages.value.push({ role: 'user', content: question })

  // 添加 AI 占位消息
  const aiMsg = { role: 'assistant', content: '', sources: [] }
  messages.value.push(aiMsg)

  asking.value = true

  // 创建 AbortController，120 秒超时自动取消
  const controller = new AbortController()
  const timeoutId = setTimeout(() => {
    controller.abort()
    console.warn('请求超时（120秒），已自动取消')
  }, 120000)

  try {
    const response = await askQuestion(activeDocId.value, question, controller.signal)

    // 检查 HTTP 状态码（非 200 时解析错误 JSON）
    if (!response.ok) {
      let errorMsg = `请求失败 (HTTP ${response.status})`
      try {
        const errData = await response.json()
        errorMsg = errData.detail || errorMsg
      } catch {}
      aiMsg.content = errorMsg
      asking.value = false
      clearTimeout(timeoutId)
      return
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = '' // 缓冲区：处理跨 chunk 的不完整 SSE 行

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      // 最后一行可能不完整，保留到下次循环
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const dataStr = line.slice(6).trim()
          if (dataStr === '[DONE]') continue
          if (!dataStr) continue

          try {
            const data = JSON.parse(dataStr)
            if (data.content) {
              aiMsg.content += data.content
            }
            if (data.sources) {
              aiMsg.sources = data.sources
            }
            if (data.error) {
              aiMsg.content = data.error
            }
          } catch {
            // JSON 解析失败，跳过（可能是格式异常的行）
          }
        }
      }
    }
  } catch (e) {
    if (e.name === 'AbortError') {
      aiMsg.content = aiMsg.content || '请求超时（120秒），请稍后重试。如果首次使用，模型可能正在下载中...'
    } else {
      aiMsg.content = '请求失败，请检查后端服务是否已启动。'
    }
    console.error('SSE 请求异常:', e)
  } finally {
    clearTimeout(timeoutId)
    asking.value = false
  }
}

// 清除历史
async function handleClearHistory() {
  if (!activeDocId.value) return
  await clearChatHistory(activeDocId.value)
  messages.value = []
  ElMessage.success('对话历史已清除')
}

// 初始化
loadDocs()
</script>
