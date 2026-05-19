@echo off
REM ############################################################################
REM 离线依赖包安装脚本 (Windows)
REM 功能：从本地离线包安装Python依赖
REM ############################################################################

setlocal enabledelayedexpansion

echo ================================
echo 离线依赖包安装脚本
echo ================================

REM 获取脚本所在目录
set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR%..
set OFFLINE_DIR=%PROJECT_ROOT%\offline_packages
set REQUIREMENTS_FILE=%OFFLINE_DIR%\requirements.txt
set VENV_DIR=%PROJECT_ROOT%\venv

echo 项目根目录: %PROJECT_ROOT%
echo 离线包目录: %OFFLINE_DIR%

REM 检查离线包目录是否存在
if not exist "%OFFLINE_DIR%" (
    echo 错误: 离线包目录不存在: %OFFLINE_DIR%
    echo 请先运行 download_offline_packages.bat 下载离线包
    exit /b 1
)

REM 检查requirements.txt是否存在
if not exist "%REQUIREMENTS_FILE%" (
    echo 错误: requirements.txt 不存在: %REQUIREMENTS_FILE%
    exit /b 1
)

echo.
echo 步骤1: 创建虚拟环境
if exist "%VENV_DIR%" (
    echo 虚拟环境已存在，是否删除并重新创建？ ^(y/n^)
    set /p response=
    if /i "!response!"=="y" (
        rmdir /s /q "%VENV_DIR%"
        python -m venv "%VENV_DIR%"
        echo ✓ 虚拟环境已重新创建
    ) else (
        echo 使用现有虚拟环境
    )
) else (
    python -m venv "%VENV_DIR%"
    echo ✓ 虚拟环境已创建
)

echo.
echo 步骤2: 激活虚拟环境
call "%VENV_DIR%\Scripts\activate.bat"
echo ✓ 虚拟环境已激活

echo.
echo 步骤3: 升级pip
REM 尝试从离线包升级pip
if exist "%OFFLINE_DIR%\pip-*.whl" (
    pip install --no-index --find-links="%OFFLINE_DIR%" pip --upgrade
    echo ✓ pip已从离线包升级
) else (
    echo 离线包中没有pip，跳过升级
)

echo.
echo 步骤4: 安装依赖包
echo 开始安装，这可能需要几分钟...

REM 从本地离线包安装
pip install ^
    --no-index ^
    --find-links="%OFFLINE_DIR%" ^
    -r "%REQUIREMENTS_FILE%"

if %ERRORLEVEL% neq 0 (
    echo ✗ 依赖包安装失败
    exit /b 1
) else (
    echo ✓ 依赖包安装成功
)

echo.
echo 步骤5: 验证安装
REM 检查是否所有依赖都已安装
pip check
if %ERRORLEVEL% equ 0 (
    echo ✓ 依赖检查通过
) else (
    echo ⚠ 依赖检查发现问题，请查看上方输出
)

echo.
echo 步骤6: 显示已安装的包
for /f %%A in ('pip list --format=freeze ^| find /c /v ""') do set INSTALLED_COUNT=%%A
echo 已安装 !INSTALLED_COUNT! 个包

echo.
echo ================================
echo 安装完成！
echo ================================
echo.
echo 虚拟环境位置: %VENV_DIR%
echo.
echo 激活虚拟环境命令:
echo   %VENV_DIR%\Scripts\activate.bat
echo.
echo 运行项目命令:
echo   python agent_framework\main.py
echo.
echo 退出虚拟环境命令:
echo   deactivate
echo.

pause
