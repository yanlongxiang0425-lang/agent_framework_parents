#!/bin/bash

###############################################################################
# 离线依赖包安装脚本 (Linux/Mac)
# 功能：从本地离线包安装Python依赖
###############################################################################

set -e  # 遇到错误立即退出

echo "================================"
echo "离线依赖包安装脚本"
echo "================================"

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 项目根目录
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OFFLINE_DIR="${PROJECT_ROOT}/offline_packages"
REQUIREMENTS_FILE="${OFFLINE_DIR}/requirements.txt"
VENV_DIR="${PROJECT_ROOT}/venv"

echo -e "${GREEN}项目根目录: ${PROJECT_ROOT}${NC}"
echo -e "${GREEN}离线包目录: ${OFFLINE_DIR}${NC}"

# 检查离线包目录是否存在
if [ ! -d "$OFFLINE_DIR" ]; then
    echo -e "${RED}错误: 离线包目录不存在: ${OFFLINE_DIR}${NC}"
    echo -e "${YELLOW}请先运行 download_offline_packages.sh 下载离线包${NC}"
    exit 1
fi

# 检查requirements.txt是否存在
if [ ! -f "$REQUIREMENTS_FILE" ]; then
    echo -e "${RED}错误: requirements.txt 不存在: ${REQUIREMENTS_FILE}${NC}"
    exit 1
fi

echo -e "${YELLOW}步骤1: 创建虚拟环境${NC}"
if [ -d "$VENV_DIR" ]; then
    echo -e "${YELLOW}虚拟环境已存在，是否删除并重新创建？ (y/n)${NC}"
    read -r response
    if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
        rm -rf "$VENV_DIR"
        python3 -m venv "$VENV_DIR"
        echo -e "${GREEN}✓ 虚拟环境已重新创建${NC}"
    else
        echo -e "${GREEN}使用现有虚拟环境${NC}"
    fi
else
    python3 -m venv "$VENV_DIR"
    echo -e "${GREEN}✓ 虚拟环境已创建${NC}"
fi

echo -e "${YELLOW}步骤2: 激活虚拟环境${NC}"
source "${VENV_DIR}/bin/activate"
echo -e "${GREEN}✓ 虚拟环境已激活${NC}"

echo -e "${YELLOW}步骤3: 升级pip${NC}"
# 尝试从离线包升级pip，如果失败则使用当前pip
if ls "${OFFLINE_DIR}"/pip-*.whl 1> /dev/null 2>&1; then
    pip install --no-index --find-links="$OFFLINE_DIR" pip --upgrade
    echo -e "${GREEN}✓ pip已从离线包升级${NC}"
else
    echo -e "${YELLOW}离线包中没有pip，跳过升级${NC}"
fi

echo -e "${YELLOW}步骤4: 验证离线包完整性${NC}"
cd "$OFFLINE_DIR"
if [ -f packages.sha256 ]; then
    echo "正在验证包校验和..."
    if sha256sum -c packages.sha256 > /dev/null 2>&1; then
        echo -e "${GREEN}✓ 离线包校验通过${NC}"
    else
        echo -e "${RED}✗ 离线包校验失败，某些包可能已损坏${NC}"
        echo -e "${YELLOW}是否继续安装？ (y/n)${NC}"
        read -r response
        if [[ ! "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
            exit 1
        fi
    fi
else
    echo -e "${YELLOW}未找到校验文件，跳过验证${NC}"
fi

echo -e "${YELLOW}步骤5: 安装依赖包${NC}"
echo "开始安装，这可能需要几分钟..."

# 从本地离线包安装
pip install \
    --no-index \
    --find-links="$OFFLINE_DIR" \
    -r "$REQUIREMENTS_FILE"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ 依赖包安装成功${NC}"
else
    echo -e "${RED}✗ 依赖包安装失败${NC}"
    exit 1
fi

echo -e "${YELLOW}步骤6: 验证安装${NC}"
# 检查是否所有依赖都已安装
pip check
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ 依赖检查通过${NC}"
else
    echo -e "${YELLOW}⚠ 依赖检查发现问题，请查看上方输出${NC}"
fi

echo -e "${YELLOW}步骤7: 显示已安装的包${NC}"
INSTALLED_COUNT=$(pip list --format=freeze | wc -l)
echo -e "${GREEN}已安装 ${INSTALLED_COUNT} 个包${NC}"

echo ""
echo -e "${GREEN}================================${NC}"
echo -e "${GREEN}安装完成！${NC}"
echo -e "${GREEN}================================${NC}"
echo ""
echo "虚拟环境位置: $VENV_DIR"
echo ""
echo "激活虚拟环境命令:"
echo "  source $VENV_DIR/bin/activate"
echo ""
echo "运行项目命令:"
echo "  python agent_framework/main.py"
echo ""
echo "退出虚拟环境命令:"
echo "  deactivate"
echo ""
