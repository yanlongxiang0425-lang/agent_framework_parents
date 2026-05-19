# 项目结构整理总结

## 一、整理前的问题

### 问题1：文档散落在根目录

根目录下有大量Markdown文档，不符合标准项目组织方式：

```
project-root/
├── ARCHITECTURE.md
├── MCP_SKILL_SUMMARY.md
├── MODEL_GATEWAY_FIX_SUMMARY.md
├── MODEL_GATEWAY_SUMMARY.md
├── OFFLINE_DEPLOYMENT_SUMMARY.md
├── RAG_MODULE_UPDATE.md
└── ...
```

### 问题2：文档分类不清晰

所有文档混在 `docs/` 目录下，没有按类型分类：
- 架构文档
- 部署文档
- 开发文档

### 问题3：缺少文档索引

用户难以快速找到需要的文档

## 二、整理后的结构

### 2.1 标准的项目结构

```
project-root/
├── README.md                    # 项目说明（根目录）
├── requirements.txt             # 依赖配置（根目录）
├── .env.example                # 环境变量示例（根目录）
├── pyproject.toml              # 项目配置（根目录）
├── .gitignore                  # Git配置（根目录）
│
├── agent_framework/            # 源代码目录
│   ├── api/
│   ├── config/
│   ├── core/
│   ├── db/
│   ├── utils/
│   ├── tests/
│   └── main.py
│
├── docs/                       # 所有文档统一放在这里
│   ├── README.md              # 文档索引
│   ├── architecture/          # 架构设计文档
│   │   └── ARCHITECTURE.md
│   ├── deployment/            # 部署相关文档
│   │   ├── OFFLINE_DEPLOYMENT.md
│   │   ├── OFFLINE_DEPLOYMENT_QUICKSTART.md
│   │   └── OFFLINE_DEPLOYMENT_SUMMARY.md
│   └── development/           # 开发与使用文档
│       ├── MCP_SKILL_USAGE.md
│       ├── MCP_SKILL_SUMMARY.md
│       ├── MODEL_GATEWAY_USAGE_FIXED.md
│       ├── MODEL_GATEWAY_FIX_SUMMARY.md
│       ├── MODEL_GATEWAY_SUMMARY.md
│       ├── RAG_USAGE.md
│       └── RAG_MODULE_UPDATE.md
│
└── scripts/                   # 脚本文件
    ├── download_offline_packages.sh
    ├── download_offline_packages.bat
    ├── install_offline_packages.sh
    └── install_offline_packages.bat
```

### 2.2 文档分类说明

| 目录 | 说明 | 存放内容 |
|------|------|---------|
| `docs/architecture/` | 架构文档 | 系统架构、模块设计、技术选型 |
| `docs/deployment/` | 部署文档 | 部署流程、环境配置、运维指南 |
| `docs/development/` | 开发文档 | 模块使用、API文档、开发指南 |

## 三、整理的操作

### 3.1 创建文档分类目录

```bash
mkdir docs/architecture
mkdir docs/deployment
mkdir docs/development
```

### 3.2 移动根目录文档

```bash
# 移动架构文档
mv ARCHITECTURE.md docs/architecture/

# 移动部署文档
mv OFFLINE_DEPLOYMENT_SUMMARY.md docs/deployment/

# 移动开发文档
mv MCP_SKILL_SUMMARY.md docs/development/
mv MODEL_GATEWAY_FIX_SUMMARY.md docs/development/
mv MODEL_GATEWAY_SUMMARY.md docs/development/
mv RAG_MODULE_UPDATE.md docs/development/
```

### 3.3 移动docs目录下的文档

```bash
# 移动部署文档
mv docs/OFFLINE_DEPLOYMENT.md docs/deployment/
mv docs/OFFLINE_DEPLOYMENT_QUICKSTART.md docs/deployment/

# 移动开发文档
mv docs/MCP_SKILL_USAGE.md docs/development/
mv docs/MODEL_GATEWAY_USAGE*.md docs/development/
mv docs/RAG_USAGE.md docs/development/
```

### 3.4 创建文档索引

创建 `docs/README.md` 文档索引文件，提供：
- 文档目录结构说明
- 快速导航链接
- 文档分类说明
- 使用建议

### 3.5 更新项目README

在根目录 `README.md` 中添加文档索引部分，方便用户快速找到详细文档。

## 四、整理的优势

### 4.1 符合业界标准

✅ **根目录简洁**
- 只保留必要的配置文件和README
- 所有文档统一在docs目录

✅ **文档分类清晰**
- architecture/ - 架构设计
- deployment/ - 部署运维
- development/ - 开发使用

✅ **易于维护**
- 新增文档有明确的分类位置
- 文档索引便于查找

### 4.2 提升用户体验

✅ **快速定位**
- 通过文档索引快速找到需要的文档
- 分类清晰，一目了然

✅ **符合预期**
- 符合开源项目的常见结构
- 用户容易上手

### 4.3 便于项目管理

✅ **文档归档**
- 所有文档有统一的位置
- 方便版本控制

✅ **扩展性强**
- 新增模块文档有明确的分类
- 不会污染根目录

## 五、文档索引结构

### 5.1 docs/README.md

提供完整的文档索引，包括：
- 文档目录结构说明
- 快速导航链接
- 文档分类说明
- 使用建议
- 更新记录

### 5.2 README.md中的文档索引

在根目录README中添加文档索引部分：
```markdown
## 📚 文档索引

详细文档请查看 [`docs/`](docs/) 目录：

### 架构文档
- [ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md)

### 部署文档
- [离线部署完整指南](docs/deployment/OFFLINE_DEPLOYMENT.md)

### 开发与使用文档
- [Model Gateway使用指南](docs/development/MODEL_GATEWAY_USAGE_FIXED.md)
- [RAG知识库使用指南](docs/development/RAG_USAGE.md)
```

## 六、最佳实践建议

### 6.1 文档编写原则

1. **分类明确**
   - 架构设计 → `docs/architecture/`
   - 部署运维 → `docs/deployment/`
   - 开发使用 → `docs/development/`

2. **命名规范**
   - 使用大写字母和下划线：`MODULE_NAME.md`
   - 或使用小写字母和连字符：`module-name.md`
   - 保持项目内一致

3. **保持索引更新**
   - 新增文档后及时更新 `docs/README.md`
   - 在根目录 `README.md` 中添加重要文档链接

### 6.2 根目录文件管理

**保留在根目录的文件：**
- `README.md` - 项目说明
- `requirements.txt` - Python依赖
- `.env.example` - 环境变量示例
- `pyproject.toml` - 项目配置
- `.gitignore` - Git配置
- `LICENSE` - 许可证

**不应出现在根目录：**
- 功能模块文档
- API文档
- 部署文档
- 开发日志

### 6.3 文档维护流程

1. **新增文档**
   - 确定文档类型
   - 放入对应目录
   - 更新文档索引

2. **更新文档**
   - 修改文档内容
   - 更新索引中的描述（如有必要）

3. **删除文档**
   - 移除文档文件
   - 更新文档索引

## 七、常见项目结构对比

### 7.1 Python项目标准结构（PEP）

```
project/
├── src/
│   └── package/
├── tests/
├── docs/
├── README.md
├── requirements.txt
└── setup.py
```

### 7.2 本项目结构

```
agent-framework/
├── agent_framework/    # 源代码（类似src/package）
├── scripts/           # 脚本文件
├── docs/             # 文档
├── README.md
├── requirements.txt
└── pyproject.toml
```

### 7.3 结构对比

| 部分 | 标准PEP | 本项目 | 说明 |
|------|---------|--------|------|
| 源代码 | src/package | agent_framework | 符合标准 |
| 测试 | tests | agent_framework/tests | 略有差异 |
| 文档 | docs | docs | 符合标准 |
| 配置 | setup.py | pyproject.toml | 更现代 |

## 八、总结

### 8.1 已完成的工作

✅ **创建文档分类目录**
- `docs/architecture/`
- `docs/deployment/`
- `docs/development/`

✅ **整理文档位置**
- 移动根目录文档到docs下
- 分类整理docs目录下的文档

✅ **创建文档索引**
- 创建 `docs/README.md` 详细索引
- 更新根目录 `README.md` 添加文档索引链接

### 8.2 项目结构现状

根目录简洁，文档分类清晰，符合业界标准：

```
project-root/
├── README.md              # 项目说明
├── requirements.txt       # 依赖配置
├── .env.example          # 环境变量示例
├── pyproject.toml        # 项目配置
├── agent_framework/      # 源代码
├── docs/                 # 所有文档
│   ├── README.md        # 文档索引
│   ├── architecture/    # 架构文档
│   ├── deployment/      # 部署文档
│   └── development/     # 开发文档
└── scripts/             # 脚本文件
```

### 8.3 后续维护建议

1. **新增文档**：放入 `docs/` 对应子目录
2. **更新索引**：及时更新 `docs/README.md`
3. **保持规范**：遵循文档分类原则

---

**整理完成时间**：2026-05-19

**符合标准**：Python项目PEP标准、开源项目最佳实践
