import os
import uuid
import fitz  # PyMuPDF
from datetime import datetime
from typing import List, Dict
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import UPLOAD_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from app.models.schemas import DocInfo
from app.services.vector_service import vector_service


def extract_text_from_pdf(file_path: str) -> tuple:
    """
    使用 PyMuPDF 提取 PDF 文本
    返回: (完整文本, 页数, 每页文本列表)
    """
    doc = fitz.open(file_path)
    pages = doc.page_count
    page_texts = []
    full_text = ""

    for page_num in range(pages):
        page = doc[page_num]
        text = page.get_text()
        page_texts.append(text)
        full_text += text + "\n"

    doc.close()
    return full_text, pages, page_texts


def chunk_text(text: str) -> List[str]:
    """
    使用 LangChain 对文本进行智能分块
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", "。", ".", "！", "？", " ", ""],
        length_function=len,
    )
    chunks = splitter.split_text(text)
    return chunks


def process_pdf(file_path: str, filename: str) -> DocInfo:
    """
    处理上传的 PDF 文件：提取文本 → 分块 → 向量化存储
    返回文档信息
    """
    # 1. 提取文本
    full_text, pages, page_texts = extract_text_from_pdf(file_path)

    if not full_text.strip():
        raise ValueError("PDF 无法提取文本内容，可能是扫描版图片 PDF")

    # 2. 文本分块
    chunks = chunk_text(full_text)
    if not chunks:
        raise ValueError("文本分块失败")

    # 3. 生成唯一文档 ID
    doc_id = uuid.uuid4().hex[:12]

    # 4. 向量化并存储到 Chroma
    vector_service.add_document(doc_id, chunks, filename)

    # 5. 构建文档信息
    doc_info = DocInfo(
        id=doc_id,
        filename=filename,
        size=os.path.getsize(file_path),
        pages=pages,
        chunks=len(chunks),
        upload_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )

    # 6. 将文档信息持久化到磁盘（简单的文本存储）
    _save_doc_info(doc_info)

    return doc_info


def get_all_docs() -> List[Dict]:
    """获取所有已上传的文档信息"""
    docs = []
    meta_file = UPLOAD_DIR / "docs_meta.txt"
    if meta_file.exists():
        with open(meta_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    parts = line.strip().split("|")
                    if len(parts) == 6:
                        docs.append({
                            "id": parts[0],
                            "filename": parts[1],
                            "size": int(parts[2]),
                            "pages": int(parts[3]),
                            "chunks": int(parts[4]),
                            "upload_time": parts[5],
                        })
    return docs


def delete_document(doc_id: str) -> bool:
    """删除文档及其向量数据"""
    try:
        # 删除向量数据
        vector_service.delete_document(doc_id)
        # 更新元数据文件
        _remove_doc_info(doc_id)
        return True
    except Exception as e:
        raise Exception(f"删除失败: {str(e)}")


def _save_doc_info(doc_info: DocInfo):
    """保存文档元信息"""
    meta_file = UPLOAD_DIR / "docs_meta.txt"
    line = f"{doc_info.id}|{doc_info.filename}|{doc_info.size}|{doc_info.pages}|{doc_info.chunks}|{doc_info.upload_time}\n"
    with open(meta_file, "a", encoding="utf-8") as f:
        f.write(line)


def _remove_doc_info(doc_id: str):
    """从元数据中移除文档信息"""
    meta_file = UPLOAD_DIR / "docs_meta.txt"
    if not meta_file.exists():
        return
    lines = []
    with open(meta_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
    with open(meta_file, "w", encoding="utf-8") as f:
        for line in lines:
            if not line.startswith(doc_id + "|"):
                f.write(line)
