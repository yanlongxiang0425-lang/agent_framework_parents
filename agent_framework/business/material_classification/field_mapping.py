from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from agent_framework.business.material_classification.excel_io import normalize_header


@dataclass
class FieldMapping:
    target_field: str
    source_field: str
    strategy: str
    confidence: float
    reason: str


STANDARD_TO_SOURCE_FIELD: Dict[str, str] = {
    "物料编码": "编号",
    "物料短描述": "短描述",
    "物料长描述": "长描述",
    "物料分类": "部件分类",
    "基本计量单位": "默认单位",
    "物料单位（BOM中单位）": "默认单位",
    "物料来源": "源",
    "采购类型": "源",
    "是否批次管理": "追踪代码",
    "是否做批次管理": "追踪代码",
    "是否版本管理": "版本",
    "是否做版本管控": "版本",
    "物料类别简称": "名称",
    "物料名称": "名称",
    "厂内机型": "厂内机型",
    "厂外/客户型号": "厂外/客户型号",
    "厂外型号": "厂外/客户型号",
    "玻璃OC或者屏型号": "玻璃OC或者屏型号",
    "OC型号": "玻璃OC或者屏型号",
    "尺寸": "尺寸",
    "颜色": "颜色",
    "品牌": "品牌",
    "出口区域/国家": "出口区域/国家",
    "出口国家": "出口区域/国家",
    "板卡方案/功能": "板卡方案/功能",
    "板卡型号": "板卡方案/功能",
    "板卡内存": "板卡方案/功能",
    "按键": "补充说明2（短描述）",
    "背光方案": "补充说明1（长描述）",
    "补充说明1": "补充说明1（长描述）",
    "补充说明2": "补充说明2（短描述）",
    "产品类别": "产品类别",
    "产品组": "产品组",
    "中类": "中类",
    "小类": "小类",
    "旧物料号": "旧物料号",
}


FIELD_ALIASES: Dict[str, List[str]] = {
    "物料编码": ["物料编码", "编号", "新料号", "物料号", "Material Code", "Number"],
    "旧物料号": ["旧物料号", "旧料号", "新标准前集团内物料唯一标识代码，简称料号"],
    "物料短描述": ["物料短描述", "短描述", "Material Name（short）"],
    "物料长描述": ["物料长描述", "长描述", "Material Name（long）"],
    "物料分类": ["物料分类", "部件分类", "分类", "Classification"],
    "基本计量单位": ["基本计量单位", "默认单位", "单位", "Unit of Measure"],
}


def map_target_field(target_field: str, available_fields: List[str]) -> FieldMapping:
    if target_field in STANDARD_TO_SOURCE_FIELD:
        source = STANDARD_TO_SOURCE_FIELD[target_field]
        if source in available_fields:
            return FieldMapping(target_field, source, "dictionary", 1.0, "命中标准字段字典")

    nfield = normalize_header(target_field)
    normalized_available = {normalize_header(field): field for field in available_fields}

    for alias_group, aliases in FIELD_ALIASES.items():
        if nfield == normalize_header(alias_group) or nfield in [normalize_header(a) for a in aliases]:
            for alias in aliases:
                source = normalized_available.get(normalize_header(alias))
                if source:
                    return FieldMapping(target_field, source, "alias", 0.92, f"命中字段别名 {alias}")

    for source in available_fields:
        nsource = normalize_header(source)
        if nfield and (nfield in nsource or nsource in nfield):
            return FieldMapping(target_field, source, "fuzzy-name", 0.82, f"与来源字段 {source} 名称相近")

    return FieldMapping(target_field, "", "unmapped", 0.0, "未命中字段字典或来源字段")
