@echo off
chcp 65001 >nul
echo.
echo ╔════════════════════════════════════════════════════════════╗
echo ║                                                            ║
echo ║              能源管理系统 - 启动脚本                         ║
echo ║              Energy Management System                       ║
echo ║                                                            ║
echo ╚════════════════════════════════════════════════════════════╝
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

:: 检查虚拟环境
if not exist "venv" (
    echo [信息] 创建虚拟环境...
    python -m venv venv
)

:: 激活虚拟环境
echo [信息] 激活虚拟环境...
call venv\Scripts\activate.bat

:: 安装依赖
echo [信息] 安装依赖包...
pip install -r requirements.txt -q

:: 检查数据库
echo [信息] 检查数据库连接...

:: 初始化数据库（首次运行）
if not exist "energy_management.db" (
    echo [信息] 初始化数据库...
    python scripts\init_db.py
)

:: 启动应用
echo.
echo [信息] 启动应用服务器...
echo.
python run.py

pause