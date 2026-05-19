"""
安全脱敏模块
基于Presidio的PII检测与脱敏
"""
from typing import Dict, List, Optional, Any
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine

from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class SecurityManager:
    """安全管理器"""
    
    _instance: Optional["SecurityManager"] = None
    
    def __new__(cls) -> "SecurityManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._analyzer = None
            cls._instance._anonymizer = None
        return cls._instance
    
    def initialize(self) -> None:
        """初始化脱敏引擎"""
        if self._analyzer is None:
            self._analyzer = AnalyzerEngine()
            self._anonymizer = AnonymizerEngine()
            logger.info("安全脱敏引擎已初始化")
    
    def analyze(
        self,
        text: str,
        language: str = "en",
        entities: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        分析文本中的敏感信息
        
        Args:
            text: 要分析的文本
            language: 语言
            entities: 要检测的实体类型列表
        
        Returns:
            检测到的敏感信息列表
        """
        if self._analyzer is None:
            self.initialize()
        
        results = self._analyzer.analyze(
            text=text,
            language=language,
            entities=entities
        )
        
        return [
            {
                "entity_type": r.entity_type,
                "start": r.start,
                "end": r.end,
                "score": r.score,
                "text": text[r.start:r.end]
            }
            for r in results
        ]
    
    def anonymize(
        self,
        text: str,
        language: str = "en",
        entities: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        脱敏处理
        
        Args:
            text: 要脱敏的文本
            language: 语言
            entities: 要脱敏的实体类型列表
        
        Returns:
            脱敏结果，包含处理后的文本
        """
        if self._analyzer is None or self._anonymizer is None:
            self.initialize()
        
        # 先分析
        analyzer_results = self._analyzer.analyze(
            text=text,
            language=language,
            entities=entities
        )
        
        # 再脱敏
        anonymized_result = self._anonymizer.anonymize(
            text=text,
            analyzer_results=analyzer_results
        )
        
        return {
            "text": anonymized_result.text,
            "items": [
                {
                    "entity_type": item.entity_type,
                    "start": item.start,
                    "end": item.end,
                    "operator": item.operator
                }
                for item in anonymized_result.items
            ]
        }
    
    def mask_sensitive_data(
        self,
        text: str,
        mask_char: str = "*"
    ) -> str:
        """
        掩码敏感数据
        
        Args:
            text: 原始文本
            mask_char: 掩码字符
        
        Returns:
            掩码后的文本
        """
        result = self.anonymize(text)
        return result["text"]
    
    def detect_pii(self, text: str) -> bool:
        """
        检测是否包含PII
        
        Args:
            text: 要检测的文本
        
        Returns:
            是否包含PII
        """
        results = self.analyze(text)
        return len(results) > 0
    
    def get_pii_types(self, text: str) -> List[str]:
        """
        获取文本中的PII类型
        
        Args:
            text: 要检测的文本
        
        Returns:
            PII类型列表
        """
        results = self.analyze(text)
        return list(set(r["entity_type"] for r in results))


# 全局安全管理器实例
security_manager = SecurityManager()


# 便捷函数
def anonymize_text(text: str) -> str:
    """脱敏文本"""
    return security_manager.mask_sensitive_data(text)


def detect_sensitive_data(text: str) -> List[Dict[str, Any]]:
    """检测敏感数据"""
    return security_manager.analyze(text)


def contains_pii(text: str) -> bool:
    """检查是否包含PII"""
    return security_manager.detect_pii(text)

