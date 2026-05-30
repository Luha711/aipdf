import uvicorn
from app.config import HOST, PORT

if __name__ == "__main__":
    print("=" * 50)
    print("  AI PDF 问答助手 - 后端服务")
    print(f"  启动地址: http://{HOST}:{PORT}")
    print(f"  API 文档: http://{HOST}:{PORT}/docs")
    print("=" * 50)
    uvicorn.run(
        "app.main:app",
        host=HOST,
        port=PORT,
        reload=True,
    )
