from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import pdf, qa
from app.services.vector_service import vector_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动/关闭时的生命周期管理"""
    # 启动时：预加载 embedding 模型（避免首次请求下载卡住）
    print("=" * 50)
    print("正在初始化 AI PDF 问答助手...")
    print("=" * 50)
    vector_service.preload_model()
    yield
    print("AI PDF 问答助手已关闭")


app = FastAPI(
    title="AI PDF 问答助手",
    description="基于 RAG 架构的智能 PDF 问答系统",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS 跨域配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(pdf.router, prefix="/api/pdf", tags=["PDF管理"])
app.include_router(qa.router, prefix="/api/qa", tags=["智能问答"])


@app.get("/")
async def root():
    return {"message": "AI PDF 问答助手 API", "version": "1.0.0"}


@app.get("/api/health")
async def health_check():
    """健康检查：返回模型加载状态"""
    return {
        "status": "ok",
        "model_loaded": vector_service._model_loaded,
        "model_name": "all-MiniLM-L6-v2",
    }
