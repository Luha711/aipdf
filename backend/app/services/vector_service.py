import os
from typing import List
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from app.config import VECTOR_DB_DIR, EMBEDDING_MODEL_NAME, TOP_K


class VectorService:
    """向量数据库服务（基于 Chroma + Sentence-Transformers）"""

    def __init__(self):
        # 初始化 Chroma 客户端（持久化模式）
        self.client = chromadb.PersistentClient(
            path=str(VECTOR_DB_DIR),
            settings=Settings(anonymized_telemetry=False),
        )
        # 懒加载 embedding 模型
        self._embedding_model = None
        self._model_loaded = False
        self._model_error = None

    def preload_model(self):
        """预加载 embedding 模型（建议启动时调用，避免首次请求卡住）"""
        if self._model_loaded:
            return True
        try:
            print(f"[INFO] 正在下载/加载 Embedding 模型: {EMBEDDING_MODEL_NAME} ...")
            print("[INFO] 首次下载约80MB，请耐心等待...")
            self._embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
            self._model_loaded = True
            self._model_error = None
            print("[OK] Embedding 模型加载完成")
            return True
        except Exception as e:
            self._model_error = str(e)
            print(f"[ERROR] Embedding 模型加载失败: {e}")
            print("[TIP] 国内用户可设置环境变量 HF_ENDPOINT=https://hf-mirror.com 使用镜像")
            return False

    @property
    def embedding_model(self):
        """懒加载 embedding 模型（首次使用时加载）"""
        if not self._model_loaded:
            if not self.preload_model():
                raise RuntimeError(
                    f"Embedding 模型加载失败: {self._model_error}\n"
                    "请检查网络连接，国内用户可设置: HF_ENDPOINT=https://hf-mirror.com"
                )
        return self._embedding_model

    def _get_collection_name(self, doc_id: str) -> str:
        return f"pdf_{doc_id}"

    def add_document(self, doc_id: str, chunks: List[str], filename: str):
        """将文档分块向量化并存入 Chroma"""
        collection_name = self._get_collection_name(doc_id)

        # 删除旧集合（如果存在）
        try:
            self.client.delete_collection(name=collection_name)
        except Exception:
            pass

        # 创建新集合
        collection = self.client.create_collection(
            name=collection_name,
            metadata={"filename": filename, "doc_id": doc_id},
        )

        # 向量化并添加
        embeddings = self.embedding_model.encode(chunks).tolist()
        ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
        metadatas = [{"chunk_index": i, "text": chunk} for i, chunk in enumerate(chunks)]

        collection.add(
            embeddings=embeddings,
            documents=chunks,
            ids=ids,
            metadatas=metadatas,
        )

    def search(self, doc_id: str, query: str) -> List[str]:
        """语义检索：根据问题检索最相关的文本片段"""
        collection_name = self._get_collection_name(doc_id)

        try:
            collection = self.client.get_collection(name=collection_name)
        except Exception:
            return []

        # 将问题向量化
        query_embedding = self.embedding_model.encode([query]).tolist()

        # 检索
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=TOP_K,
            include=["documents"],
        )

        # 提取文档内容
        if results and results["documents"] and results["documents"][0]:
            return results["documents"][0]
        return []

    def delete_document(self, doc_id: str):
        """删除文档的向量集合"""
        collection_name = self._get_collection_name(doc_id)
        try:
            self.client.delete_collection(name=collection_name)
        except Exception:
            pass

    def get_collection_count(self, doc_id: str) -> int:
        """获取文档的向量数量"""
        collection_name = self._get_collection_name(doc_id)
        try:
            collection = self.client.get_collection(name=collection_name)
            return collection.count()
        except Exception:
            return 0


# 全局单例，确保模型只加载一次，所有模块共享
vector_service = VectorService()
