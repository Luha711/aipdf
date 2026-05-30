from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class DocInfo(BaseModel):
    """文档信息"""
    id: str
    filename: str
    size: int
    pages: int
    chunks: int
    upload_time: str


class AskRequest(BaseModel):
    """提问请求"""
    doc_id: str
    question: str


class AskResponse(BaseModel):
    """提问响应（非流式）"""
    answer: str
    sources: List[str] = []


class DocDeleteResponse(BaseModel):
    """删除响应"""
    success: bool
    message: str
