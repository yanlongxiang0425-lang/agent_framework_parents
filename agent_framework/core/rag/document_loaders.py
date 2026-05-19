"""
文档加载器模块
支持多种文档格式的加载和解析
"""
from typing import List, Dict, Any, Optional
from pathlib import Path
import os
from langchain_core.documents import Document

from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class DocumentLoader:
    """文档加载器基类"""
    
    def load(self, file_path: str) -> List[Document]:
        """加载文档"""
        raise NotImplementedError


class TextLoader(DocumentLoader):
    """文本文件加载器"""
    
    def load(self, file_path: str, encoding: str = "utf-8") -> List[Document]:
        """加载文本文件"""
        with open(file_path, 'r', encoding=encoding) as f:
            content = f.read()
        
        return [Document(
            page_content=content,
            metadata={
                "source": file_path,
                "file_type": "txt",
                "file_name": os.path.basename(file_path)
            }
        )]


class ExcelLoader(DocumentLoader):
    """Excel文件加载器"""
    
    def load(
        self,
        file_path: str,
        sheet_name: Optional[str] = None,
        header: bool = True
    ) -> List[Document]:
        """
        加载Excel文件
        
        Args:
            file_path: Excel文件路径
            sheet_name: 工作表名称（默认加载所有工作表）
            header: 是否有表头
        
        Returns:
            Document列表，每行作为一个文档
        """
        try:
            import pandas as pd
        except ImportError:
            raise ImportError("需要安装pandas和openpyxl: pip install pandas openpyxl")
        
        documents = []
        
        # 读取Excel文件
        if sheet_name:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
        else:
            # 读取所有工作表
            excel_file = pd.ExcelFile(file_path)
            for sheet in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet)
                docs = self._dataframe_to_documents(df, file_path, sheet, header)
                documents.extend(docs)
            return documents
        
        return self._dataframe_to_documents(df, file_path, sheet_name, header)
    
    def _dataframe_to_documents(
        self,
        df,
        file_path: str,
        sheet_name: str,
        header: bool
    ) -> List[Document]:
        """将DataFrame转换为Document列表"""
        documents = []
        
        for idx, row in df.iterrows():
            # 将每行转换为文本
            if header:
                content_parts = []
                for col in df.columns:
                    value = row[col]
                    if pd.notna(value):
                        content_parts.append(f"{col}: {value}")
                content = "\n".join(content_parts)
            else:
                content = " | ".join([str(v) for v in row if pd.notna(v)])
            
            documents.append(Document(
                page_content=content,
                metadata={
                    "source": file_path,
                    "file_type": "excel",
                    "file_name": os.path.basename(file_path),
                    "sheet_name": sheet_name,
                    "row_index": idx
                }
            ))
        
        return documents


class PDFLoader(DocumentLoader):
    """PDF文件加载器"""
    
    def load(self, file_path: str) -> List[Document]:
        """加载PDF文件"""
        try:
            from langchain_community.document_loaders import PyPDFLoader
        except ImportError:
            raise ImportError("需要安装pypdf: pip install pypdf")
        
        loader = PyPDFLoader(file_path)
        pages = loader.load()
        
        # 添加额外元数据
        for i, page in enumerate(pages):
            page.metadata["file_type"] = "pdf"
            page.metadata["file_name"] = os.path.basename(file_path)
            page.metadata["page_number"] = i + 1
        
        return pages


class WordLoader(DocumentLoader):
    """Word文档加载器"""
    
    def load(self, file_path: str) -> List[Document]:
        """加载Word文档"""
        try:
            from langchain_community.document_loaders import Docx2txtLoader
        except ImportError:
            raise ImportError("需要安装docx2txt: pip install docx2txt")
        
        loader = Docx2txtLoader(file_path)
        docs = loader.load()
        
        for doc in docs:
            doc.metadata["file_type"] = "word"
            doc.metadata["file_name"] = os.path.basename(file_path)
        
        return docs


class CSVLoader(DocumentLoader):
    """CSV文件加载器"""
    
    def load(
        self,
        file_path: str,
        delimiter: str = ",",
        header: bool = True
    ) -> List[Document]:
        """加载CSV文件"""
        try:
            import pandas as pd
        except ImportError:
            raise ImportError("需要安装pandas: pip install pandas")
        
        df = pd.read_csv(file_path, delimiter=delimiter)
        documents = []
        
        for idx, row in df.iterrows():
            if header:
                content_parts = []
                for col in df.columns:
                    value = row[col]
                    if pd.notna(value):
                        content_parts.append(f"{col}: {value}")
                content = "\n".join(content_parts)
            else:
                content = " | ".join([str(v) for v in row if pd.notna(v)])
            
            documents.append(Document(
                page_content=content,
                metadata={
                    "source": file_path,
                    "file_type": "csv",
                    "file_name": os.path.basename(file_path),
                    "row_index": idx
                }
            ))
        
        return documents


class MarkdownLoader(DocumentLoader):
    """Markdown文件加载器"""
    
    def load(self, file_path: str) -> List[Document]:
        """加载Markdown文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return [Document(
            page_content=content,
            metadata={
                "source": file_path,
                "file_type": "markdown",
                "file_name": os.path.basename(file_path)
            }
        )]


class UniversalDocumentLoader:
    """通用文档加载器"""
    
    LOADERS = {
        '.txt': TextLoader,
        '.xlsx': ExcelLoader,
        '.xls': ExcelLoader,
        '.pdf': PDFLoader,
        '.docx': WordLoader,
        '.doc': WordLoader,
        '.csv': CSVLoader,
        '.md': MarkdownLoader,
        '.markdown': MarkdownLoader,
    }
    
    @classmethod
    def load(cls, file_path: str, **kwargs) -> List[Document]:
        """
        根据文件扩展名自动选择加载器
        
        Args:
            file_path: 文件路径
            **kwargs: 传递给具体加载器的参数
        
        Returns:
            Document列表
        """
        path = Path(file_path)
        ext = path.suffix.lower()
        
        if ext not in cls.LOADERS:
            raise ValueError(f"不支持的文件类型: {ext}")
        
        loader_class = cls.LOADERS[ext]
        loader = loader_class()
        
        logger.info(f"使用 {loader_class.__name__} 加载文件: {file_path}")
        
        return loader.load(file_path, **kwargs)
    
    @classmethod
    def load_directory(
        cls,
        directory: str,
        recursive: bool = True,
        **kwargs
    ) -> List[Document]:
        """
        加载目录下的所有文档
        
        Args:
            directory: 目录路径
            recursive: 是否递归加载子目录
            **kwargs: 传递给具体加载器的参数
        
        Returns:
            Document列表
        """
        documents = []
        directory_path = Path(directory)
        
        if recursive:
            pattern = "**/*"
        else:
            pattern = "*"
        
        for file_path in directory_path.glob(pattern):
            if file_path.is_file():
                ext = file_path.suffix.lower()
                if ext in cls.LOADERS:
                    try:
                        docs = cls.load(str(file_path), **kwargs)
                        documents.extend(docs)
                        logger.info(f"已加载文件: {file_path}")
                    except Exception as e:
                        logger.error(f"加载文件失败 {file_path}: {e}")
        
        logger.info(f"共加载 {len(documents)} 个文档")
        return documents
    
    @classmethod
    def get_supported_extensions(cls) -> List[str]:
        """获取支持的文件扩展名列表"""
        return list(cls.LOADERS.keys())

