# 项目文档索引

## 文档目录结构

本项目的文档按照以下结构组织：

```
docs/
├── architecture/        # 架构设计文档
│   └── ARCHITECTURE.md  # 系统架构详细说明
├── deployment/          # 部署相关文档
│   ├── OFFLINE_DEPLOYMENT.md           # 离线部署完整指南
│   ├── OFFLINE_DEPLOYMENT_QUICKSTART.md # 离线部署快速参考
│   └── OFFLINE_DEPLOYMENT_SUMMARY.md   # 离线部署实现总结
├── development/         # 开发与使用文档
│   ├── MCP_SKILL_USAGE.md              # MCP与Skill模块使用指南
│   ├── MCP_SKILL_SUMMARY.md            # MCP与Skill模块实现总结
│   ├── MODEL_GATEWAY_USAGE_FIXED.md    # Model Gateway使用指南（修正版）
│   ├── MODEL_GATEWAY_FIX_SUMMARY.md    # Model Gateway修正总结
│   ├── MODEL_GATEWAY_SUMMARY.md        # Model Gateway实现总结
│   ├── RAG_USAGE.md                    # RAG知识库使用指南
│   └── RAG_MODULE_UPDATE.md            # RAG模块更新说明
└── README.md            # 本文档索引
```

## 快速导航

### 一、架构文档

#### [ARCHITECTURE.md](./architecture/ARCHITECTURE.md)
完整的系统架构文档，包括：
- 项目概述与技术栈
- 分层架构详解（API层、配置层、核心层、数据层）
- Agent工作流设计
- RAG知识库模块
- Model Gateway模型网关
- MCP与Skill扩展模块
- 扩展指南与部署建议

### 二、部署文档

#### [离线部署完整指南](./deployment/OFFLINE_DEPLOYMENT.md)
详细的离线部署说明，适用于企业内网环境：
- 离线部署流程
- 下载与安装脚本使用
- 常见问题解决
- 最佳实践

#### [离线部署快速参考](./deployment/OFFLINE_DEPLOYMENT_QUICKSTART.md)
快速参考指南：
- 5步快速部署
- 常用命令
- 检查清单

#### [离线部署实现总结](./deployment/OFFLINE_DEPLOYMENT_SUMMARY.md)
离线部署方案的实现细节：
- 脚本功能说明
- 技术实现原理
- 兼容性考虑

### 三、开发与使用文档

#### Model Gateway模块

##### [Model Gateway使用指南（修正版）](./development/MODEL_GATEWAY_USAGE_FIXED.md)
Model Gateway模块的完整使用说明：
- 功能概述
- 配置说明
- API接口
- Python代码示例
- 使用场景

##### [Model Gateway修正总结](./development/MODEL_GATEWAY_FIX_SUMMARY.md)
Model Gateway需求的修正说明：
- 需求理解修正
- 代码修改内容
- 使用示例

#### RAG知识库模块

##### [RAG知识库使用指南](./development/RAG_USAGE.md)
RAG知识库的完整使用说明：
- 文档导入（Excel、PDF、Word等）
- 文本分片策略
- 知识检索
- API接口

##### [RAG模块更新说明](./development/RAG_MODULE_UPDATE.md)
RAG知识库模块的更新内容：
- 新增功能说明
- Excel导入流程
- 使用示例

#### MCP与Skill模块

##### [MCP与Skill使用指南](./development/MCP_SKILL_USAGE.md)
MCP和Skill扩展模块的完整使用说明：
- MCP服务器管理
- MCP工具调用
- Skill技能注册
- 智能路由
- API接口

##### [MCP与Skill实现总结](./development/MCP_SKILL_SUMMARY.md)
MCP和Skill模块的实现细节：
- 核心组件说明
- 架构设计
- 与框架集成

## 文档分类说明

### architecture/
存放系统架构设计文档，包括：
- 整体架构设计
- 模块划分
- 技术选型
- 设计模式

### deployment/
存放部署相关文档，包括：
- 部署流程
- 环境配置
- 运维指南
- 离线部署

### development/
存放开发和使用文档，包括：
- 模块使用指南
- API文档
- 开发指南
- 功能更新说明

## 根目录文件说明

根目录下保留以下重要文件：

| 文件 | 说明 |
|------|------|
| `README.md` | 项目说明文档 |
| `requirements.txt` | Python依赖配置 |
| `.env.example` | 环境变量示例 |
| `pyproject.toml` | 项目配置文件 |
| `.gitignore` | Git忽略配置 |
| `scripts/` | 部署脚本目录 |
| `agent_framework/` | 源代码目录 |

## 更新记录

### 2026-05-19
- 重新组织项目文档结构
- 创建文档分类目录（architecture、deployment、development）
- 移动所有文档到docs目录下
- 创建文档索引文件

## 使用建议

1. **新用户**：建议先阅读 [README.md](../README.md) 了解项目基本信息
2. **架构了解**：阅读 [ARCHITECTURE.md](./architecture/ARCHITECTURE.md) 了解系统设计
3. **部署项目**：参考 [deployment/](./deployment/) 目录下的文档
4. **开发使用**：参考 [development/](./development/) 目录下对应模块的文档

## 文档维护

文档更新原则：
- 新增模块文档放入 `development/` 目录
- 架构调整文档放入 `architecture/` 目录
- 部署相关文档放入 `deployment/` 目录
- 保持本索引文件的更新
