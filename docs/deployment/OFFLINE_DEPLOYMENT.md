# 离线部署脚本使用说明

## 一、概述

本项目提供完整的离线部署方案，适用于内网环境无法访问外网的情况。

## 二、使用流程

### 2.1 在有网络的环境

#### 步骤1：下载离线依赖包

```bash
# Linux/Mac
bash scripts/download_offline_packages.sh

# Windows
scripts\download_offline_packages.bat
```

**执行内容：**
- 创建 `offline_packages/` 目录
- 下载所有依赖包（whl格式）
- 下载依赖包的索引信息
- 生成requirements.txt的备份

#### 步骤2：打包传输

将以下内容打包传输到内网环境：
- `offline_packages/` 目录
- `requirements.txt`
- `scripts/install_offline_packages.sh`（或.bat）

### 2.2 在内网环境

#### 步骤1：安装离线依赖包

```bash
# Linux/Mac
bash scripts/install_offline_packages.sh

# Windows
scripts\install_offline_packages.bat
```

**执行内容：**
- 创建虚拟环境（可选）
- 从本地whl文件安装所有依赖
- 验证安装结果

#### 步骤2：验证安装

```bash
# 激活虚拟环境
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate      # Windows

# 验证依赖
pip list

# 运行项目
python agent_framework/main.py
```

## 三、详细说明

### 3.1 下载的包内容

下载的离线包包括：
- Python wheel文件（.whl）
- 源码包（.tar.gz，如果wheel不可用）
- 依赖索引信息

### 3.2 兼容性说明

**平台兼容性：**
- 下载时指定目标平台：`--platform linux_x86_64`
- 或在目标平台直接下载

**Python版本：**
- 需要确保Python版本一致
- 推荐使用Python 3.10+

### 3.3 常见问题

**Q1: 下载的包不全怎么办？**
A: 运行 `pip download` 会自动下载所有依赖，包括间接依赖

**Q2: 内网安装失败怎么办？**
A: 检查错误日志，可能需要补充下载缺失的包

**Q3: 如何更新离线包？**
A: 修改requirements.txt后，重新运行下载脚本

## 四、进阶用法

### 4.1 指定平台下载

```bash
# 下载Linux平台的包（在Windows上下载）
pip download -r requirements.txt \
  --platform linux_x86_64 \
  --python-version 310 \
  --only-binary=:all: \
  -d offline_packages
```

### 4.2 指定镜像源

```bash
# 使用阿里云镜像
pip download -r requirements.txt \
  --index-url https://mirrors.aliyun.com/pypi/simple/ \
  -d offline_packages
```

### 4.3 验证离线包完整性

```bash
# 检查下载的包
pip check offline_packages/*.whl

# 测试离线安装（在有网环境测试）
pip install --no-index --find-links=offline_packages -r requirements.txt
```

## 五、文件说明

| 文件 | 说明 |
|------|------|
| `scripts/download_offline_packages.sh` | Linux/Mac下载脚本 |
| `scripts/download_offline_packages.bat` | Windows下载脚本 |
| `scripts/install_offline_packages.sh` | Linux/Mac安装脚本 |
| `scripts/install_offline_packages.bat` | Windows安装脚本 |
| `offline_packages/` | 离线包存储目录 |

## 六、示例

### 示例1：完整流程（Linux）

```bash
# 步骤1: 在外网环境下载
git clone https://github.com/your-repo/agent-framework.git
cd agent-framework
bash scripts/download_offline_packages.sh

# 步骤2: 打包
tar -czf offline_deploy.tar.gz offline_packages/ requirements.txt scripts/

# 步骤3: 传输到内网（使用U盘、FTP等方式）
scp offline_deploy.tar.gz user@internal-server:/path/to/deploy/

# 步骤4: 在内网环境解压并安装
tar -xzf offline_deploy.tar.gz
bash scripts/install_offline_packages.sh

# 步骤5: 运行项目
python agent_framework/main.py
```

### 示例2：完整流程（Windows）

```cmd
REM 步骤1: 在外网环境下载
git clone https://github.com/your-repo/agent-framework.git
cd agent-framework
scripts\download_offline_packages.bat

REM 步骤2: 打包
REM 使用压缩工具打包 offline_packages/ requirements.txt scripts/

REM 步骤3: 传输到内网（使用U盘、FTP等方式）

REM 步骤4: 在内网环境解压并安装
scripts\install_offline_packages.bat

REM 步骤5: 运行项目
python agent_framework\main.py
```

## 七、注意事项

1. **Python版本一致性**
   - 确保内网环境的Python版本与外网环境一致
   - 推荐使用相同的Python 3.10+版本

2. **操作系统一致性**
   - 如果跨平台部署，需要指定目标平台下载
   - 或者在目标平台上重新下载离线包

3. **虚拟环境**
   - 推荐使用虚拟环境隔离项目依赖
   - 脚本会自动创建venv虚拟环境

4. **磁盘空间**
   - offline_packages/目录可能占用1-2GB空间
   - 确保有足够的磁盘空间

5. **依赖更新**
   - 更新依赖后需要重新下载离线包
   - 建议在requirements.txt中指定固定版本号

## 八、故障排查

### 问题1：pip download失败

**原因**：网络问题或镜像源不可用

**解决**：
```bash
# 更换镜像源
pip download -r requirements.txt \
  --index-url https://pypi.tuna.tsinghua.edu.cn/simple \
  -d offline_packages
```

### 问题2：离线安装失败

**原因**：缺少依赖包或平台不兼容

**解决**：
```bash
# 检查缺失的包
pip install --no-index --find-links=offline_packages -r requirements.txt --dry-run

# 手动下载缺失的包
pip download package_name -d offline_packages
```

### 问题3：版本冲突

**原因**：依赖版本不兼容

**解决**：
```bash
# 检查依赖冲突
pip check

# 使用pip-tools解决依赖
pip-compile requirements.in
```

## 九、最佳实践

1. **版本锁定**
   - 在requirements.txt中指定精确版本号
   - 使用 `pip freeze > requirements.txt` 锁定版本

2. **定期更新**
   - 定期在外网环境更新并重新下载离线包
   - 保持依赖包的安全更新

3. **测试验证**
   - 在外网环境测试离线安装是否成功
   - 确保所有功能正常运行

4. **文档记录**
   - 记录离线部署的详细步骤
   - 记录遇到的问题和解决方案

## 十、联系支持

如果在使用离线部署过程中遇到问题，请：
1. 查看错误日志
2. 参考故障排查章节
3. 联系技术支持团队
