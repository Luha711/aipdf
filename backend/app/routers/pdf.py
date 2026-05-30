import os
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.config import UPLOAD_DIR
from app.services.pdf_service import process_pdf, get_all_docs, delete_document
from app.utils.file_utils import allowed_file, validate_file_size

router = APIRouter()


@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    """上传 PDF 文件"""
    # 校验文件类型
    if not allowed_file(file.filename):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")

    # 读取文件内容
    content = await file.read()

    # 校验文件大小
    if not validate_file_size(len(content)):
        raise HTTPException(status_code=400, detail="文件大小不能超过 50MB")

    # 保存文件
    file_id = uuid.uuid4().hex[:10]
    safe_filename = f"{file_id}_{file.filename}"
    file_path = UPLOAD_DIR / safe_filename
    with open(file_path, "wb") as f:
        f.write(content)

    # 处理 PDF：提取文本、分块、向量化
    try:
        doc_info = process_pdf(str(file_path), file.filename)
        return {"success": True, "doc": doc_info.model_dump()}
    except Exception as e:
        # 处理失败则删除上传的文件
        if file_path.exists():
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"处理失败: {str(e)}")


@router.get("/list")
async def list_pdfs():
    """获取已上传文档列表"""
    docs = get_all_docs()
    return {"success": True, "docs": docs, "total": len(docs)}


@router.delete("/{doc_id}")
async def delete_pdf(doc_id: str):
    """删除文档及其向量数据"""
    try:
        delete_document(doc_id)
        return {"success": True, "message": f"文档 {doc_id} 已删除"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
