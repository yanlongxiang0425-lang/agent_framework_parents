"""
RAG知识库API路由模块
提供知识库管理、文档导入、知识检索接口
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import Optional
import os
import tempfile

from agent_framework.config.settings import settings
from agent_framework.core.rag.knowledge_base import kb_manager
from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/knowledge-base", tags=["知识库管理"])


# ============ 知识库管理接口 ============

@router.post("/create")
async def create_knowledge_base(
    name: str = Form(..., description="知识库名称"),
    description: str = Form("", description="知识库描述"),
    chunk_size: Optional[int] = Form(None, description="分片大小"),
    chunk_overlap: Optional[int] = Form(None, description="分片重叠大小"),
):
    """
    创建知识库
    
    Args:
        name: 知识库名称
        description: 知识库描述
        chunk_size: 分片大小（字符数）
        chunk_overlap: 分片重叠大小
    
    Returns:
        知识库信息
    """
    try:
        kb = kb_manager.create_knowledge_base(
            name=name,
            description=description,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        
        return {
            "message": "知识库创建成功",
            "kb_id": kb.kb_id,
            "name": kb.name,
            "stats": kb.get_stats()
        }
    
    except Exception as e:
        logger.error(f"创建知识库失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_knowledge_bases():
    """
    列出所有知识库
    
    Returns:
        知识库列表
    """
    try:
        kbs = kb_manager.list_knowledge_bases()
        return {
            "total": len(kbs),
            "knowledge_bases": kbs
        }
    except Exception as e:
        logger.error(f"获取知识库列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{kb_id}")
async def get_knowledge_base(kb_id: str):
    """
    获取知识库详情
    
    Args:
        kb_id: 知识库ID
    
    Returns:
        知识库详情
    """
    kb = kb_manager.get_knowledge_base(kb_id)
    
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在")
    
    return kb.get_stats()


@router.delete("/{kb_id}")
async def delete_knowledge_base(kb_id: str):
    """
    删除知识库
    
    Args:
        kb_id: 知识库ID
    
    Returns:
        删除结果
    """
    success = kb_manager.delete_knowledge_base(kb_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="知识库不存在")
    
    return {"message": "知识库删除成功", "kb_id": kb_id}


# ============ 文档导入接口 ============

@router.post("/{kb_id}/import/file")
async def import_file(
    kb_id: str,
    file_path: str = Form(..., description="文件路径"),
    metadata: Optional[str] = Form(None, description="额外元数据(JSON格式)")
):
    """
    导入单个文件到知识库
    
    Args:
        kb_id: 知识库ID
        file_path: 文件路径
        metadata: 额外元数据(JSON格式)
    
    Returns:
        导入结果
    """
    try:
        kb = kb_manager.get_knowledge_base(kb_id)
        if not kb:
            raise HTTPException(status_code=404, detail="知识库不存在")
        
        # 解析元数据
        meta = {}
        if metadata:
            import json
            meta = json.loads(metadata)
        
        # 导入文件
        chunk_count = await kb.import_file(file_path, metadata=meta)
        
        return {
            "message": "文件导入成功",
            "kb_id": kb_id,
            "file_path": file_path,
            "chunk_count": chunk_count
        }
    
    except Exception as e:
        logger.error(f"导入文件失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{kb_id}/import/upload")
async def upload_file(
    kb_id: str,
    file: UploadFile = File(..., description="上传的文件"),
    metadata: Optional[str] = Form(None, description="额外元数据(JSON格式)")
):
    """
    上传文件到知识库
    
    Args:
        kb_id: 知识库ID
        file: 上传的文件
        metadata: 额外元数据(JSON格式)
    
    Returns:
        导入结果
    """
    try:
        kb = kb_manager.get_knowledge_base(kb_id)
        if not kb:
            raise HTTPException(status_code=404, detail="知识库不存在")
        
        # 保存上传的文件到临时目录
        temp_dir = tempfile.mkdtemp()
        file_path = os.path.join(temp_dir, file.filename)
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # 解析元数据
        meta = {
            "filename": file.filename,
            "content_type": file.content_type
        }
        if metadata:
            import json
            meta.update(json.loads(metadata))
        
        # 导入文件
        chunk_count = await kb.import_file(file_path, metadata=meta)
        
        # 清理临时文件
        os.remove(file_path)
        os.rmdir(temp_dir)
        
        return {
            "message": "文件上传导入成功",
            "kb_id": kb_id,
            "filename": file.filename,
            "chunk_count": chunk_count
        }
    
    except Exception as e:
        logger.error(f"上传文件失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{kb_id}/import/directory")
async def import_directory(
    kb_id: str,
    directory: str = Form(..., description="目录路径"),
    recursive: bool = Form(True, description="是否递归导入子目录"),
    metadata: Optional[str] = Form(None, description="额外元数据(JSON格式)")
):
    """
    导入目录下的所有文件到知识库
    
    Args:
        kb_id: 知识库ID
        directory: 目录路径
        recursive: 是否递归导入子目录
        metadata: 额外元数据(JSON格式)
    
    Returns:
        导入结果
    """
    try:
        kb = kb_manager.get_knowledge_base(kb_id)
        if not kb:
            raise HTTPException(status_code=404, detail="知识库不存在")
        
        # 解析元数据
        meta = {}
        if metadata:
            import json
            meta = json.loads(metadata)
        
        # 导入目录
        chunk_count = await kb.import_directory(
            directory,
            recursive=recursive,
            metadata=meta
        )
        
        return {
            "message": "目录导入成功",
            "kb_id": kb_id,
            "directory": directory,
            "recursive": recursive,
            "chunk_count": chunk_count
        }
    
    except Exception as e:
        logger.error(f"导入目录失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ 知识检索接口 ============

@router.post("/{kb_id}/search")
async def search_knowledge_base(
    kb_id: str,
    query: str = Form(..., description="查询文本"),
    top_k: int = Form(5, description="返回数量"),
    use_rerank: bool = Form(True, description="是否使用重排")
):
    """
    搜索知识库
    
    Args:
        kb_id: 知识库ID
        query: 查询文本
        top_k: 返回数量
        use_rerank: 是否使用重排
    
    Returns:
        搜索结果
    """
    try:
        kb = kb_manager.get_knowledge_base(kb_id)
        if not kb:
            raise HTTPException(status_code=404, detail="知识库不存在")
        
        # 搜索
        results = await kb.search(
            query=query,
            top_k=top_k,
            use_rerank=use_rerank
        )
        
        return {
            "kb_id": kb_id,
            "query": query,
            "total": len(results),
            "results": results
        }
    
    except Exception as e:
        logger.error(f"知识库搜索失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ 文件类型支持接口 ============

@router.get("/supported-file-types")
async def get_supported_file_types():
    """
    获取支持的文件类型列表
    
    Returns:
        支持的文件扩展名列表
    """
    from agent_framework.core.rag.document_loaders import UniversalDocumentLoader
    
    extensions = UniversalDocumentLoader.get_supported_extensions()
    
    return {
        "supported_file_types": extensions,
        "total": len(extensions)
    }
