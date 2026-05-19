"""
向量存储模块
基于PGVector的向量检索
适配LangChain 1.3.x版本
"""
from typing import Any, Dict, List, Optional
from sqlalchemy import Column, String, Text, JSON, Float, Index
from pgvector.sqlalchemy import Vector

from agent_framework.db.database import Base, vector_db_manager
from agent_framework.config.settings import settings
from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class DocumentEmbedding(Base):
    """文档向量表"""
    __tablename__ = "document_embeddings"
    
    id = Column(String(36), primary_key=True)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(1024))
    doc_metadata = Column("metadata", JSON, default=dict)
    source = Column(String(255))
    score = Column(Float, default=0.0)
    
    __table_args__ = (
        Index('ix_embedding', embedding, postgresql_using='ivfflat',
              postgresql_with={'lists': 100},
              postgresql_ops={'embedding': 'vector_cosine_ops'}),
    )


class VectorStore:
    """向量存储管理器"""
    
    def __init__(self, embedding_dimension: Optional[int] = None):
        self.embedding_dimension = embedding_dimension or settings.embedding_dimension
        self._embedding_model = None
    
    async def initialize(self) -> None:
        """初始化Embedding模型"""
        if self._embedding_model is None:
            # LangChain 1.3.x: 使用langchain_huggingface替代langchain_community.embeddings
            from langchain_huggingface import HuggingFaceEmbeddings
            
            self._embedding_model = HuggingFaceEmbeddings(
                model_name=settings.embedding_model,
                model_kwargs={"device": settings.embedding_device}
            )
            logger.info(f"Embedding模型已加载: {settings.embedding_model}")
    
    def embed_text(self, text: str) -> List[float]:
        """文本向量化"""
        if self._embedding_model is None:
            raise RuntimeError("Embedding模型未初始化")
        return self._embedding_model.embed_query(text)
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """批量文本向量化"""
        if self._embedding_model is None:
            raise RuntimeError("Embedding模型未初始化")
        return self._embedding_model.embed_documents(texts)
    
    async def add_document(
        self,
        doc_id: str,
        content: str,
        metadata: Optional[Dict] = None,
        source: Optional[str] = None
    ) -> None:
        """添加文档"""
        await self.initialize()
        embedding = self.embed_text(content)
        
        async with vector_db_manager.get_session() as session:
            doc = DocumentEmbedding(
                id=doc_id,
                content=content,
                embedding=embedding,
                doc_metadata=metadata or {},
                source=source
            )
            session.add(doc)
    
    async def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        """批量添加文档"""
        await self.initialize()
        
        texts = [doc["content"] for doc in documents]
        embeddings = self.embed_texts(texts)
        
        async with vector_db_manager.get_session() as session:
            for doc, embedding in zip(documents, embeddings):
                doc_obj = DocumentEmbedding(
                    id=doc["id"],
                    content=doc["content"],
                    embedding=embedding,
                    doc_metadata=doc.get("metadata", {}),
                    source=doc.get("source")
                )
                session.add(doc_obj)
    
    async def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter_metadata: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """相似度搜索"""
        await self.initialize()
        query_embedding = self.embed_text(query)
        
        async with vector_db_manager.get_session() as session:
            sql = f"""
                SELECT id, content, metadata, source,
                       1 - (embedding <=> :embedding) as score
                FROM {DocumentEmbedding.__tablename__}
                ORDER BY embedding <=> :embedding
                LIMIT :k
            """
            
            result = await session.execute(
                sql,
                {"embedding": str(query_embedding), "k": k}
            )
            
            rows = result.fetchall()
            
            documents = []
            for row in rows:
                doc = {
                    "id": row.id,
                    "content": row.content,
                    "metadata": row.doc_metadata,
                    "source": row.source,
                    "score": float(row.score)
                }
                
                if filter_metadata:
                    match = all(
                        (doc.get("metadata") or {}).get(k) == v
                        for k, v in filter_metadata.items()
                    )
                    if not match:
                        continue
                
                documents.append(doc)
            
            return documents
    
    async def delete_document(self, doc_id: str) -> bool:
        """删除文档"""
        async with vector_db_manager.get_session() as session:
            sql = f"DELETE FROM {DocumentEmbedding.__tablename__} WHERE id = :id"
            result = await session.execute(sql, {"id": doc_id})
            return result.rowcount > 0


# 全局向量存储实例
vector_store = VectorStore()


# Reranker
class Reranker:
    """重排器"""
    
    def __init__(self):
        self._model = None
    
    async def initialize(self) -> None:
        """初始化Rerank模型"""
        if self._model is None:
            from FlagEmbedding import FlagReranker
            
            self._model = FlagReranker(
                settings.rerank_model,
                use_fp16=True
            )
            logger.info(f"Rerank模型已加载: {settings.rerank_model}")
    
    def rerank(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """重排文档"""
        if not documents:
            return []
        
        pairs = [[query, doc["content"]] for doc in documents]
        scores = self._model.compute_score(pairs, normalize=True)
        
        for doc, score in zip(documents, scores):
            doc["rerank_score"] = float(score)
        
        sorted_docs = sorted(
            documents,
            key=lambda x: x["rerank_score"],
            reverse=True
        )
        
        return sorted_docs[:top_k]


# 全局重排器实例
reranker = Reranker()

