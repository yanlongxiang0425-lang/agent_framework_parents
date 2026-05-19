"""
知识库管理模块
提供完整的知识库管理功能：创建、导入文档、分片、向量化、检索
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import os
from pathlib import Path

from langchain_core.documents import Document

from agent_framework.core.rag.document_loaders import UniversalDocumentLoader
from agent_framework.core.rag.text_splitters import SmartTextSplitter, create_text_splitter
from agent_framework.config.settings import settings
from agent_framework.db.vector_store import vector_store, reranker
from agent_framework.db.database import db_manager
from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class KnowledgeBase:
    """知识库管理类"""
    
    def __init__(
        self,
        kb_id: str,
        name: str,
        description: str = "",
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
        embedding_model: Optional[str] = None,
    ):
        """
        初始化知识库
        
        Args:
            kb_id: 知识库ID
            name: 知识库名称
            description: 知识库描述
            chunk_size: 分片大小
            chunk_overlap: 分片重叠大小
            embedding_model: Embedding模型名称
        """
        self.kb_id = kb_id
        self.name = name
        self.description = description
        self.chunk_size = chunk_size if chunk_size is not None else settings.rag_chunk_size
        self.chunk_overlap = (
            chunk_overlap if chunk_overlap is not None else settings.rag_chunk_overlap
        )
        self.embedding_model = embedding_model or settings.embedding_model
        
        # 文档计数器
        self.document_count = 0
        self.chunk_count = 0
        self.created_at = datetime.utcnow()
    
    async def import_file(
        self,
        file_path: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        导入单个文件到知识库
        
        Args:
            file_path: 文件路径
            metadata: 额外的元数据
        
        Returns:
            导入的chunk数量
        """
        logger.info(f"开始导入文件: {file_path}")
        
        # 1. 加载文档
        documents = UniversalDocumentLoader.load(file_path)
        
        # 2. 添加知识库元数据
        for doc in documents:
            doc.metadata["kb_id"] = self.kb_id
            doc.metadata["kb_name"] = self.name
            if metadata:
                doc.metadata.update(metadata)
        
        # 3. 分片
        splitter = SmartTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )
        chunks = splitter.split(documents)
        
        # 4. 向量化并存储
        doc_list = []
        for i, chunk in enumerate(chunks):
            chunk_id = str(uuid.uuid4())
            chunk.metadata["chunk_index"] = i
            chunk.metadata["total_chunks"] = len(chunks)
            chunk.metadata["imported_at"] = datetime.utcnow().isoformat()
            
            doc_list.append({
                "id": chunk_id,
                "content": chunk.page_content,
                "metadata": chunk.metadata,
                "source": file_path
            })
        
        await vector_store.add_documents(doc_list)
        
        # 更新计数
        self.document_count += 1
        self.chunk_count += len(chunks)
        
        logger.info(f"文件导入完成: {file_path}, 生成 {len(chunks)} 个chunk")
        return len(chunks)
    
    async def import_directory(
        self,
        directory: str,
        recursive: bool = True,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        导入目录下的所有文件
        
        Args:
            directory: 目录路径
            recursive: 是否递归导入子目录
            metadata: 额外的元数据
        
        Returns:
            导入的chunk总数
        """
        logger.info(f"开始导入目录: {directory}")
        
        # 1. 加载所有文档
        documents = UniversalDocumentLoader.load_directory(directory, recursive=recursive)
        
        if not documents:
            logger.warning(f"目录中没有找到支持的文档: {directory}")
            return 0
        
        # 2. 添加知识库元数据
        for doc in documents:
            doc.metadata["kb_id"] = self.kb_id
            doc.metadata["kb_name"] = self.name
            if metadata:
                doc.metadata.update(metadata)
        
        # 3. 分片
        splitter = SmartTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )
        chunks = splitter.split(documents)
        
        # 4. 向量化并存储
        doc_list = []
        for i, chunk in enumerate(chunks):
            chunk_id = str(uuid.uuid4())
            chunk.metadata["chunk_index"] = i
            chunk.metadata["total_chunks"] = len(chunks)
            chunk.metadata["imported_at"] = datetime.utcnow().isoformat()
            
            doc_list.append({
                "id": chunk_id,
                "content": chunk.page_content,
                "metadata": chunk.metadata,
                "source": chunk.metadata.get("source", "")
            })
        
        await vector_store.add_documents(doc_list)
        
        # 更新计数
        file_count = len(set(doc.metadata.get("source") for doc in documents))
        self.document_count += file_count
        self.chunk_count += len(chunks)
        
        logger.info(f"目录导入完成: {directory}, {file_count} 个文件, {len(chunks)} 个chunk")
        return len(chunks)
    
    async def import_documents(
        self,
        documents: List[Document],
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        导入Document对象列表
        
        Args:
            documents: Document列表
            metadata: 额外的元数据
        
        Returns:
            导入的chunk数量
        """
        # 添加知识库元数据
        for doc in documents:
            doc.metadata["kb_id"] = self.kb_id
            doc.metadata["kb_name"] = self.name
            if metadata:
                doc.metadata.update(metadata)
        
        # 分片
        splitter = SmartTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )
        chunks = splitter.split(documents)
        
        # 向量化并存储
        doc_list = []
        for i, chunk in enumerate(chunks):
            chunk_id = str(uuid.uuid4())
            chunk.metadata["chunk_index"] = i
            chunk.metadata["total_chunks"] = len(chunks)
            chunk.metadata["imported_at"] = datetime.utcnow().isoformat()
            
            doc_list.append({
                "id": chunk_id,
                "content": chunk.page_content,
                "metadata": chunk.metadata,
                "source": chunk.metadata.get("source", "")
            })
        
        await vector_store.add_documents(doc_list)
        
        self.chunk_count += len(chunks)
        
        logger.info(f"文档导入完成: {len(chunks)} 个chunk")
        return len(chunks)
    
    async def search(
        self,
        query: str,
        top_k: int = 5,
        use_rerank: bool = True,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索知识库
        
        Args:
            query: 查询文本
            top_k: 返回数量
            use_rerank: 是否使用重排
            filter_metadata: 元数据过滤条件
        
        Returns:
            搜索结果列表
        """
        # 添加知识库过滤条件
        if filter_metadata is None:
            filter_metadata = {}
        filter_metadata["kb_id"] = self.kb_id
        
        # 搜索
        results = await vector_store.similarity_search(
            query=query,
            k=top_k * 2 if use_rerank else top_k,
            filter_metadata=filter_metadata
        )
        
        # 重排
        if use_rerank and results:
            await reranker.initialize()
            results = reranker.rerank(query, results, top_k=top_k)
        
        logger.info(f"知识库搜索: {query}, 返回 {len(results)} 条结果")
        return results
    
    async def delete_by_source(self, source: str) -> int:
        """按来源删除文档"""
        count = await vector_store.delete_by_source(source)
        self.chunk_count -= count
        logger.info(f"删除文档: {source}, {count} 个chunk")
        return count
    
    def get_stats(self) -> Dict[str, Any]:
        """获取知识库统计信息"""
        return {
            "kb_id": self.kb_id,
            "name": self.name,
            "description": self.description,
            "document_count": self.document_count,
            "chunk_count": self.chunk_count,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "embedding_model": self.embedding_model,
            "created_at": self.created_at.isoformat()
        }


class KnowledgeBaseManager:
    """知识库管理器"""
    
    def __init__(self):
        self._knowledge_bases: Dict[str, KnowledgeBase] = {}
    
    def create_knowledge_base(
        self,
        name: str,
        description: str = "",
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
        embedding_model: Optional[str] = None,
    ) -> KnowledgeBase:
        """
        创建知识库
        
        Args:
            name: 知识库名称
            description: 描述
            chunk_size: 分片大小
            chunk_overlap: 分片重叠大小
            embedding_model: Embedding模型
        
        Returns:
            知识库实例
        """
        kb_id = str(uuid.uuid4())
        
        kb = KnowledgeBase(
            kb_id=kb_id,
            name=name,
            description=description,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            embedding_model=embedding_model
        )
        
        self._knowledge_bases[kb_id] = kb
        
        logger.info(f"创建知识库: {name} (ID: {kb_id})")
        return kb
    
    def get_knowledge_base(self, kb_id: str) -> Optional[KnowledgeBase]:
        """获取知识库"""
        return self._knowledge_bases.get(kb_id)
    
    def list_knowledge_bases(self) -> List[Dict[str, Any]]:
        """列出所有知识库"""
        return [kb.get_stats() for kb in self._knowledge_bases.values()]
    
    def delete_knowledge_base(self, kb_id: str) -> bool:
        """删除知识库"""
        if kb_id in self._knowledge_bases:
            del self._knowledge_bases[kb_id]
            logger.info(f"删除知识库: {kb_id}")
            return True
        return False


# 全局知识库管理器
kb_manager = KnowledgeBaseManager()

