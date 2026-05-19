#!/bin/bash

###############################################################################
# 离线依赖包下载脚本 (Linux/Mac)
# 功能：下载所有Python依赖包到本地目录，用于离线部署
###############################################################################

set -e  # 遇到错误立即退出

echo "================================"
echo "离线依赖包下载脚本"
echo "================================"

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 项目根目录
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OFFLINE_DIR="${PROJECT_ROOT}/offline_packages"
REQUIREMENTS_FILE="${PROJECT_ROOT}/requirements.txt"

echo -e "${GREEN}项目根目录: ${PROJECT_ROOT}${NC}"
echo -e "${GREEN}离线包目录: ${OFFLINE_DIR}${NC}"

# 检查requirements.txt是否存在
if [ ! -f "$REQUIREMENTS_FILE" ]; then
    echo -e "${RED}错误: requirements.txt 不存在${NC}"
    exit 1
fi

echo -e "${YELLOW}步骤1: 创建离线包目录${NC}"
mkdir -p "$OFFLINE_DIR"
echo "离线包目录已创建: $OFFLINE_DIR"

echo -e "${YELLOW}步骤2: 清理旧的离线包${NC}"
rm -rf "${OFFLINE_DIR:?}"/*
echo "已清理旧的离线包"

echo -e "${YELLOW}步骤3: 下载依赖包${NC}"
echo "开始下载，这可能需要几分钟..."

# 使用阿里云镜像加速（可选）
# 如果使用阿里云镜像，取消下面的注释
# INDEX_URL="--index-url https://mirrors.aliyun.com/pypi/simple/"

pip download \
    -r "$REQUIREMENTS_FILE" \
    -d "$OFFLINE_DIR" \
    $INDEX_URL \
    --timeout 60 \
    --retries 3

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ 依赖包下载成功${NC}"
else
    echo -e "${RED}✗ 依赖包下载失败${NC}"
    exit 1
fi

echo -e "${YELLOW}步骤4: 生成依赖索引${NC}"
# 生成包列表文件
cd "$OFFLINE_DIR"
ls -1 *.whl > wheel_packages.txt 2>/dev/null || touch wheel_packages.txt
ls -1 *.tar.gz >> wheel_packages.txt 2>/dev/null || true

PACKAGE_COUNT=$(wc -l < wheel_packages.txt)
echo -e "${GREEN}已下载 ${PACKAGE_COUNT} 个包${NC}"

echo -e "${YELLOW}步骤5: 复制requirements.txt到离线包目录${NC}"
cp "$REQUIREMENTS_FILE" "$OFFLINE_DIR/requirements.txt"
echo "requirements.txt已复制"

echo -e "${YELLOW}步骤6: 生成包校验信息${NC}"
cd "$OFFLINE_DIR"
sha256sum *.whl *.tar.gz 2>/dev/null > packages.sha256 || true
echo "校验信息已生成"

echo -e "${YELLOW}步骤7: 统计信息${NC}"
TOTAL_SIZE=$(du -sh "$OFFLINE_DIR" | cut -f1)
echo -e "${GREEN}离线包总大小: ${TOTAL_SIZE}${NC}"

echo ""
echo -e "${GREEN}================================${NC}"
echo -e "${GREEN}下载完成！${NC}"
echo -e "${GREEN}================================${NC}"
echo ""
echo "下一步操作："
echo "1. 将 offline_packages/ 目录打包"
echo "2. 传输到内网环境"
echo "3. 运行 install_offline_packages.sh 安装"
echo ""
echo "打包命令示例："
echo "  tar -czf offline_packages.tar.gz offline_packages/"
echo ""
