from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.models.schemas import AskRequest
from app.services.qa_service import ask_stream, get_history, clear_history

router = APIRouter()


@router.post("/ask")
async def ask_question(req: AskRequest):
    """提问接口（SSE 流式返回）"""
    if not req.doc_id or not req.question.strip():
        raise HTTPException(status_code=400, detail="文档ID和问题不能为空")

    return StreamingResponse(
        ask_stream(req.doc_id, req.question.strip()),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/history/{doc_id}")
async def chat_history(doc_id: str):
    """获取某文档的对话历史"""
    history = get_history(doc_id)
    return {"success": True, "history": history, "total": len(history) // 2}


@router.delete("/history/{doc_id}")
async def clear_chat_history(doc_id: str):
    """清除对话历史"""
    clear_history(doc_id)
    return {"success": True, "message": "对话历史已清除"}
