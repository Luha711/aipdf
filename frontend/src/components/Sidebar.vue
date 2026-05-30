<template>
  <div class="sidebar">
    <div class="sidebar-header">
      <h2>
        <el-icon class="icon"><Document /></el-icon>
        AI PDF 问答
      </h2>
    </div>

    <div class="upload-area">
      <el-upload
        :auto-upload="false"
        :show-file-list="false"
        accept=".pdf"
        :on-change="handleFileChange"
        drag
      >
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">
          点击或拖拽上传 PDF
        </div>
        <template #tip>
          <div class="el-upload__tip">仅支持 .pdf 文件，最大 50MB</div>
        </template>
      </el-upload>
    </div>

    <div class="doc-list">
      <div v-if="docs.length === 0" class="doc-list-empty">
        <el-icon :size="40"><FolderOpened /></el-icon>
        <p>暂无文档，上传一个 PDF 开始吧</p>
      </div>
      <div
        v-for="doc in docs"
        :key="doc.id"
        class="doc-list-item"
        :class="{ active: doc.id === activeDocId }"
        @click="$emit('select-doc', doc)"
      >
        <div class="doc-name">
          <el-icon style="margin-right: 4px"><Document /></el-icon>
          {{ doc.filename }}
        </div>
        <div class="doc-meta">
          {{ doc.pages }} 页 · {{ doc.chunks }} 个片段 · {{ formatTime(doc.upload_time) }}
        </div>
        <div class="doc-actions">
          <el-button
            type="danger"
            size="small"
            text
            @click.stop="$emit('delete', doc)"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ElMessage } from 'element-plus'

const props = defineProps({
  docs: { type: Array, default: () => [] },
  activeDocId: { type: String, default: null },
  uploading: { type: Boolean, default: false },
})

const emit = defineEmits(['select-doc', 'upload', 'delete'])

function handleFileChange(file) {
  const raw = file.raw
  if (!raw.name.toLowerCase().endsWith('.pdf')) {
    ElMessage.error('仅支持 PDF 文件')
    return
  }
  if (raw.size > 50 * 1024 * 1024) {
    ElMessage.error('文件大小不能超过 50MB')
    return
  }
  emit('upload', raw)
}

function formatTime(timeStr) {
  if (!timeStr) return ''
  return timeStr.split(' ')[0] // 只显示日期
}
</script>
