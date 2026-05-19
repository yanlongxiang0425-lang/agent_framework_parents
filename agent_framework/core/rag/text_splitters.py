"""
文本分片器模块
支持多种分片策略：按字符数、按token数、按段落、语义分片等
"""
from typing import List, Dict, Any, Optional, Callable
from langchain_core.documents import Document
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
    CharacterTextSplitter,
    TokenTextSplitter,
    MarkdownHeaderTextSplitter,
    HTMLHeaderTextSplitter,
    LatexTextSplitter
)

from agent_framework.config.settings import settings
from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class ChunkConfig:
    """分片配置"""
    
    def __init__(
        self,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
        length_function: Callable = len,
        separators: Optional[List[str]] = None,
        is_separator_regex: bool = False,
        model_name: Optional[str] = None,
    ):
        """
        分片配置
        
        Args:
            chunk_size: 分片大小（字符数或token数）
            chunk_overlap: 分片重叠大小
            length_function: 计算长度的函数
            separators: 分隔符列表
            is_separator_regex: 分隔符是否为正则表达式
            model_name: 用于token计数的模型名称
        """
        self.chunk_size = chunk_size if chunk_size is not None else settings.rag_chunk_size
        self.chunk_overlap = (
            chunk_overlap if chunk_overlap is not None else settings.rag_chunk_overlap
        )
        self.length_function = length_function
        self.separators = separators
        self.is_separator_regex = is_separator_regex
        self.model_name = model_name or settings.token_counter_model


class TextSplitter:
    """文本分片器基类"""
    
    def __init__(self, config: ChunkConfig):
        self.config = config
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """分片文档列表"""
        raise NotImplementedError


class RecursiveTextSplitter(TextSplitter):
    """
    递归字符文本分片器
    
    按照分隔符列表递归分片，优先使用较大的分隔符
    适用于普通文本
    """
    
    def __init__(self, config: ChunkConfig):
        super().__init__(config)
        
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            length_function=config.length_function,
            separators=config.separators or ["\n\n", "\n", " ", ""],
            is_separator_regex=config.is_separator_regex
        )
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """分片文档"""
        chunks = self.splitter.split_documents(documents)
        logger.info(f"将 {len(documents)} 个文档分片为 {len(chunks)} 个chunk")
        return chunks


class CharacterTextSplitter(TextSplitter):
    """
    字符文本分片器
    
    按照指定分隔符分片
    """
    
    def __init__(self, config: ChunkConfig, separator: str = "\n\n"):
        super().__init__(config)
        
        self.splitter = CharacterTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            separator=separator
        )
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """分片文档"""
        chunks = self.splitter.split_documents(documents)
        logger.info(f"将 {len(documents)} 个文档分片为 {len(chunks)} 个chunk")
        return chunks


class TokenTextSplitter(TextSplitter):
    """
    Token文本分片器
    
    按照token数分片，适用于需要精确控制token数量的场景
    """
    
    def __init__(self, config: ChunkConfig):
        super().__init__(config)
        
        self.splitter = TokenTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            model_name=config.model_name
        )
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """分片文档"""
        chunks = self.splitter.split_documents(documents)
        logger.info(f"将 {len(documents)} 个文档分片为 {len(chunks)} 个chunk")
        return chunks


class MarkdownSplitter(TextSplitter):
    """
    Markdown文本分片器
    
    按照Markdown标题结构分片
    """
    
    def __init__(
        self,
        config: ChunkConfig,
        headers_to_split_on: Optional[List[tuple]] = None
    ):
        super().__init__(config)
        
        # 默认按照标题分片
        self.headers_to_split_on = headers_to_split_on or [
            ("#", "Header 1"),
            ("##", "Header 2"),
            ("###", "Header 3"),
        ]
        
        self.splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=self.headers_to_split_on
        )
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """分片Markdown文档"""
        chunks = []
        
        for doc in documents:
            if doc.metadata.get("file_type") == "markdown":
                md_chunks = self.splitter.split_text(doc.page_content)
                chunks.extend(md_chunks)
            else:
                chunks.append(doc)
        
        logger.info(f"将 {len(documents)} 个Markdown文档分片为 {len(chunks)} 个chunk")
        return chunks


class HTMLSplitter(TextSplitter):
    """
    HTML文本分片器
    
    按照HTML标题结构分片
    """
    
    def __init__(
        self,
        config: ChunkConfig,
        headers_to_split_on: Optional[List[tuple]] = None
    ):
        super().__init__(config)
        
        self.headers_to_split_on = headers_to_split_on or [
            ("h1", "Header 1"),
            ("h2", "Header 2"),
            ("h3", "Header 3"),
        ]
        
        self.splitter = HTMLHeaderTextSplitter(
            headers_to_split_on=self.headers_to_split_on
        )
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """分片HTML文档"""
        chunks = []
        
        for doc in documents:
            if doc.metadata.get("file_type") in ["html", "htm"]:
                html_chunks = self.splitter.split_text(doc.page_content)
                chunks.extend(html_chunks)
            else:
                chunks.append(doc)
        
        logger.info(f"将 {len(documents)} 个HTML文档分片为 {len(chunks)} 个chunk")
        return chunks


class LatexSplitter(TextSplitter):
    """
    LaTeX文本分片器
    
    按照LaTeX章节结构分片
    """
    
    def __init__(self, config: ChunkConfig):
        super().__init__(config)
        
        self.splitter = LatexTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap
        )
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """分片LaTeX文档"""
        chunks = self.splitter.split_documents(documents)
        logger.info(f"将 {len(documents)} 个LaTeX文档分片为 {len(chunks)} 个chunk")
        return chunks


class SemanticSplitter(TextSplitter):
    """
    语义文本分片器
    
    基于语义相似度进行分片，保持语义完整性
    """
    
    def __init__(
        self,
        config: ChunkConfig,
        breakpoint_threshold_type: str = "percentile",
        breakpoint_threshold_amount: float = 0.95
    ):
        super().__init__(config)
        
        try:
            from langchain_experimental.text_splitter import SemanticChunker
            from langchain_huggingface import HuggingFaceEmbeddings
            from agent_framework.config.settings import settings
        except ImportError as exc:
            raise ImportError(
                "需要安装 langchain-experimental 与 langchain-huggingface"
            ) from exc

        embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": settings.embedding_device},
        )
        self.splitter = SemanticChunker(
            embeddings=embeddings,
            breakpoint_threshold_type=breakpoint_threshold_type,
            breakpoint_threshold_amount=breakpoint_threshold_amount,
        )
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """语义分片文档"""
        chunks = self.splitter.split_documents(documents)
        logger.info(f"将 {len(documents)} 个文档语义分片为 {len(chunks)} 个chunk")
        return chunks


class SmartTextSplitter:
    """
    智能文本分片器
    
    根据文档类型自动选择最佳分片策略
    """
    
    def __init__(
        self,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
        model_name: Optional[str] = None,
    ):
        self.config = ChunkConfig(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            model_name=model_name,
        )
    
    def split(self, documents: List[Document]) -> List[Document]:
        """
        智能分片文档
        
        Args:
            documents: 文档列表
        
        Returns:
            分片后的文档列表
        """
        # 按文件类型分组
        docs_by_type: Dict[str, List[Document]] = {}
        
        for doc in documents:
            file_type = doc.metadata.get("file_type", "text")
            if file_type not in docs_by_type:
                docs_by_type[file_type] = []
            docs_by_type[file_type].append(doc)
        
        # 对不同类型使用不同分片策略
        all_chunks = []
        
        for file_type, type_docs in docs_by_type.items():
            chunks = self._split_by_type(type_docs, file_type)
            all_chunks.extend(chunks)
        
        logger.info(f"智能分片: {len(documents)} 个文档 -> {len(all_chunks)} 个chunk")
        return all_chunks
    
    def _split_by_type(
        self,
        documents: List[Document],
        file_type: str
    ) -> List[Document]:
        """根据文件类型选择分片策略"""
        
        if file_type == "markdown":
            splitter = MarkdownSplitter(self.config)
            return splitter.split_documents(documents)
        
        elif file_type in ["html", "htm"]:
            splitter = HTMLSplitter(self.config)
            return splitter.split_documents(documents)
        
        elif file_type == "latex":
            splitter = LatexSplitter(self.config)
            return splitter.split_documents(documents)
        
        else:
            # 默认使用递归字符分片
            splitter = RecursiveTextSplitter(self.config)
            return splitter.split_documents(documents)


def create_text_splitter(
    splitter_type: str = "recursive",
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
    **kwargs
) -> TextSplitter:
    """
    创建文本分片器
    
    Args:
        splitter_type: 分片器类型
            - "recursive": 递归字符分片
            - "character": 字符分片
            - "token": Token分片
            - "markdown": Markdown分片
            - "html": HTML分片
            - "latex": LaTeX分片
            - "semantic": 语义分片
        chunk_size: 分片大小
        chunk_overlap: 分片重叠大小
        **kwargs: 其他参数
    
    Returns:
        文本分片器实例
    """
    config = ChunkConfig(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )
    
    splitters = {
        "recursive": RecursiveTextSplitter,
        "character": CharacterTextSplitter,
        "token": TokenTextSplitter,
        "markdown": MarkdownSplitter,
        "html": HTMLSplitter,
        "latex": LatexSplitter,
        "semantic": SemanticSplitter,
    }
    
    if splitter_type not in splitters:
        raise ValueError(f"不支持的分片器类型: {splitter_type}")
    
    splitter_class = splitters[splitter_type]
    return splitter_class(config, **kwargs)

