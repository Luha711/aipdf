import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000,
})

// PDF 相关接口
export function uploadPdf(file, onProgress) {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/pdf/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: onProgress,
  })
}

export function getDocList() {
  return api.get('/pdf/list')
}

export function deleteDoc(docId) {
  return api.delete(`/pdf/${docId}`)
}

// 问答接口（SSE 流式，带超时控制）
export function askQuestion(docId, question, signal) {
  return fetch('/api/qa/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ doc_id: docId, question }),
    signal, // 支持 AbortController 取消
  })
}

export function getChatHistory(docId) {
  return api.get(`/qa/history/${docId}`)
}

export function clearChatHistory(docId) {
  return api.delete(`/qa/history/${docId}`)
}

// 健康检查
export function healthCheck() {
  return api.get('/health')
}
