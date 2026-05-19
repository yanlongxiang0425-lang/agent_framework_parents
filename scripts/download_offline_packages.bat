@echo off
REM ############################################################################
REM 离线依赖包下载脚本 (Windows)
REM 功能：下载所有Python依赖包到本地目录，用于离线部署
REM ############################################################################

setlocal enabledelayedexpansion

echo ================================
echo 离线依赖包下载脚本
echo ================================

REM 获取脚本所在目录
set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR%..
set OFFLINE_DIR=%PROJECT_ROOT%\offline_packages
set REQUIREMENTS_FILE=%PROJECT_ROOT%\requirements.txt

echo 项目根目录: %PROJECT_ROOT%
echo 离线包目录: %OFFLINE_DIR%

REM 检查requirements.txt是否存在
if not exist "%REQUIREMENTS_FILE%" (
    echo 错误: requirements.txt 不存在
    exit /b 1
)

echo.
echo 步骤1: 创建离线包目录
if not exist "%OFFLINE_DIR%" mkdir "%OFFLINE_DIR%"
echo 离线包目录已创建: %OFFLINE_DIR%

echo.
echo 步骤2: 清理旧的离线包
del /Q "%OFFLINE_DIR%\*.*" 2>nul
echo 已清理旧的离线包

echo.
echo 步骤3: 下载依赖包
echo 开始下载，这可能需要几分钟...

REM 使用阿里云镜像加速（可选）
REM 如果使用阿里云镜像，取消下面的注释
REM set INDEX_URL=--index-url https://mirrors.aliyun.com/pypi/simple/

pip download ^
    -r "%REQUIREMENTS_FILE%" ^
    -d "%OFFLINE_DIR%" ^
    %INDEX_URL% ^
    --timeout 60 ^
    --retries 3

if %ERRORLEVEL% neq 0 (
    echo ✗ 依赖包下载失败
    exit /b 1
) else (
    echo ✓ 依赖包下载成功
)

echo.
echo 步骤4: 生成依赖索引
cd /d "%OFFLINE_DIR%"
dir /B *.whl > wheel_packages.txt 2>nul
dir /B *.tar.gz >> wheel_packages.txt 2>nul

REM 统计包数量
for /f %%A in ('type wheel_packages.txt ^| find /c /v ""') do set PACKAGE_COUNT=%%A
echo 已下载 !PACKAGE_COUNT! 个包

echo.
echo 步骤5: 复制requirements.txt到离线包目录
copy "%REQUIREMENTS_FILE%" "%OFFLINE_DIR%\requirements.txt" >nul
echo requirements.txt已复制

echo.
echo 步骤6: 生成包校验信息
cd /d "%OFFLINE_DIR%"
REM Windows下使用certutil生成校验和
if exist "*.whl" (
    for %%f in (*.whl) do (
        certutil -hashfile "%%f" SHA256 >> packages.sha256
    )
)
if exist "*.tar.gz" (
    for %%f in (*.tar.gz) do (
        certutil -hashfile "%%f" SHA256 >> packages.sha256
    )
)
echo 校验信息已生成

echo.
echo 步骤7: 统计信息
REM 计算目录大小
for /f "tokens=3" %%a in ('dir /s "%OFFLINE_DIR%" ^| findstr /C:"File(s)"') do set TOTAL_SIZE=%%a
echo 离线包总大小: %TOTAL_SIZE% 字节

echo.
echo ================================
echo 下载完成！
echo ================================
echo.
echo 下一步操作：
echo 1. 将 offline_packages\ 目录打包
echo 2. 传输到内网环境
echo 3. 运行 install_offline_packages.bat 安装
echo.
echo 打包命令示例：
echo   使用压缩工具打包 offline_packages\ 目录
echo.

pause
