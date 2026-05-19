# 离线部署快速参考

## 一、快速开始（5步完成）

### 在外网环境

```bash
# 步骤1: 进入项目目录
cd agent-framework

# 步骤2: 下载离线包
bash scripts/download_offline_packages.sh  # Linux/Mac
# 或
scripts\download_offline_packages.bat       # Windows

# 步骤3: 打包
tar -czf offline_deploy.tar.gz offline_packages/ requirements.txt scripts/
# 或Windows下使用压缩工具

# 步骤4: 传输
# 使用U盘、FTP、SCP等方式传输到内网
```

### 在内网环境

```bash
# 步骤5: 安装
tar -xzf offline_deploy.tar.gz
bash scripts/install_offline_packages.sh  # Linux/Mac
# 或
scripts\install_offline_packages.bat       # Windows
```

## 二、常用命令

### 下载相关

```bash
# 基础下载
bash scripts/download_offline_packages.sh

# 指定镜像源下载
pip download -r requirements.txt \
  --index-url https://mirrors.aliyun.com/pypi/simple/ \
  -d offline_packages

# 指定平台下载
pip download -r requirements.txt \
  --platform linux_x86_64 \
  --python-version 310 \
  -d offline_packages
```

### 安装相关

```bash
# 安装离线包
bash scripts/install_offline_packages.sh

# 手动安装（不使用脚本）
python -m venv venv
source venv/bin/activate  # Linux/Mac
pip install --no-index --find-links=offline_packages -r requirements.txt

# 验证安装
pip list
pip check
```

## 三、镜像源列表

| 镜像源 | URL |
|--------|-----|
| 阿里云 | https://mirrors.aliyun.com/pypi/simple/ |
| 清华大学 | https://pypi.tuna.tsinghua.edu.cn/simple |
| 华为云 | https://repo.huaweicloud.com/repository/pypi/simple |
| 腾讯云 | https://mirrors.cloud.tencent.com/pypi/simple |

## 四、目录结构

```
agent-framework/
├── offline_packages/           # 离线包目录
│   ├── *.whl                  # Python wheel包
│   ├── *.tar.gz               # 源码包
│   ├── requirements.txt       # 依赖列表
│   ├── wheel_packages.txt     # 包列表
│   └── packages.sha256        # 校验文件
├── scripts/
│   ├── download_offline_packages.sh   # 下载脚本(Linux/Mac)
│   ├── download_offline_packages.bat  # 下载脚本(Windows)
│   ├── install_offline_packages.sh    # 安装脚本(Linux/Mac)
│   └── install_offline_packages.bat   # 安装脚本(Windows)
├── requirements.txt            # 依赖配置
└── venv/                       # 虚拟环境
```

## 五、常见问题

### Q1: 下载速度慢

**解决方案：使用国内镜像源**
```bash
pip download -r requirements.txt \
  --index-url https://mirrors.aliyun.com/pypi/simple/ \
  -d offline_packages
```

### Q2: 安装失败 - 缺少依赖

**解决方案：补充下载缺失的包**
```bash
# 查看缺失的包
pip install --no-index --find-links=offline_packages -r requirements.txt

# 根据错误信息补充下载
pip download package_name -d offline_packages
```

### Q3: 跨平台部署

**解决方案：在目标平台下载或指定平台**
```bash
# 在Windows上下载Linux的包
pip download -r requirements.txt \
  --platform linux_x86_64 \
  --python-version 310 \
  --only-binary=:all: \
  -d offline_packages
```

### Q4: 更新依赖后如何重新打包

**解决方案：**
```bash
# 1. 修改requirements.txt
# 2. 重新运行下载脚本
bash scripts/download_offline_packages.sh
# 3. 重新打包传输
```

## 六、检查清单

### 下载前检查

- [ ] Python版本是否一致
- [ ] requirements.txt是否最新
- [ ] 磁盘空间是否充足（至少2GB）

### 安装前检查

- [ ] offline_packages目录是否存在
- [ ] requirements.txt是否存在
- [ ] Python版本是否一致
- [ ] 磁盘空间是否充足

### 安装后检查

- [ ] 虚拟环境是否创建成功
- [ ] 依赖是否全部安装
- [ ] pip check是否通过
- [ ] 项目是否能正常启动

## 七、大小参考

| 依赖类型 | 大小估计 |
|---------|---------|
| 基础框架（langchain, fastapi等） | ~500MB |
| ML相关（transformers, torch等） | ~2GB |
| 数据处理（pandas, numpy等） | ~200MB |
| **总计** | **1-2GB** |

## 八、时间估算

| 操作 | 时间估计 |
|------|---------|
| 下载离线包 | 5-15分钟（视网络速度） |
| 打包传输 | 5-10分钟（视传输方式） |
| 离线安装 | 3-10分钟（视包数量） |
| **总计** | **15-35分钟** |

## 九、最佳实践

1. **版本锁定**
   ```bash
   # 使用精确版本号
   langchain==1.3.1
   # 而不是
   langchain>=1.3.0
   ```

2. **定期更新**
   - 每月更新一次离线包
   - 关注安全更新

3. **测试验证**
   - 在外网环境测试离线安装
   - 确保所有功能正常

4. **文档记录**
   - 记录Python版本
   - 记录操作系统版本
   - 记录部署时间

## 十、故障排查

### 问题：pip download失败

```bash
# 检查网络连接
ping pypi.org

# 尝试使用镜像
pip download -r requirements.txt \
  --index-url https://mirrors.aliyun.com/pypi/simple/ \
  -d offline_packages

# 增加超时时间
pip download -r requirements.txt \
  --timeout 120 \
  --retries 5 \
  -d offline_packages
```

### 问题：离线安装失败

```bash
# 检查Python版本
python --version

# 检查包完整性
cd offline_packages
sha256sum -c packages.sha256

# 手动安装单个包测试
pip install --no-index --find-links=. package_name
```

### 问题：虚拟环境创建失败

```bash
# 检查Python是否安装
python --version

# 检查venv模块
python -m venv --help

# 使用virtualenv替代
pip install virtualenv
virtualenv venv
```

## 十一、联系支持

如遇到无法解决的问题，请提供以下信息：
1. 操作系统版本
2. Python版本
3. 完整错误日志
4. requirements.txt内容

---

**快速帮助：**
- 详细文档：`docs/OFFLINE_DEPLOYMENT.md`
- 下载脚本：`scripts/download_offline_packages.sh`
- 安装脚本：`scripts/install_offline_packages.sh`
