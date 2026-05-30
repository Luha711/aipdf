# AI PDF 问答助手

基于 RAG 架构的智能 PDF 问答系统。上传 PDF → 语义检索 → DeepSeek 大模型生成答案。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python + FastAPI + LangChain |
| 向量库 | Chroma + Sentence-Transformers |
| 大模型 | DeepSeek API |
| 前端 | Vue3 + Element Plus |

## 快速开始

### 1. 配置 DeepSeek API Key

编辑 `backend/.env`（或设置系统环境变量）：

```
DEEPSEEK_API_KEY=sk-your-api-key-here
```

注册获取：https://platform.deepseek.com

### 2. 启动后端

```bash
cd backend
pip install -r requirements.txt
python run.py
```

后端启动在 http://localhost:8000，API 文档 http://localhost:8000/docs

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端启动在 http://localhost:5173

### 4. 使用

1. 浏览器打开 http://localhost:5173
2. 左侧上传 PDF 文件
3. 点击文档选中
4. 输入问题，开始提问

## 项目结构

```
D:\aipdf\
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口
│   │   ├── config.py             # 配置
│   │   ├── routers/              # API 路由
│   │   │   ├── pdf.py            # PDF 上传/列表/删除
│   │   │   └── qa.py             # 问答接口
│   │   ├── services/             # 业务逻辑
│   │   │   ├── pdf_service.py    # PDF 解析 + 分块
│   │   │   ├── vector_service.py # Chroma 向量库
│   │   │   └── qa_service.py     # RAG + DeepSeek
│   │   ├── models/schemas.py     # 数据模型
│   │   └── utils/file_utils.py   # 工具函数
│   ├── uploads/                   # PDF 存储
│   ├── vector_db/                 # 向量持久化
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── App.vue
│   │   ├── components/
│   │   │   ├── Sidebar.vue       # 上传 + 文档列表
│   │   │   ├── ChatArea.vue      # 对话区
│   │   │   └── MessageBubble.vue # 消息气泡
│   │   └── api/index.js
│   └── vite.config.js
└── README.md
```
