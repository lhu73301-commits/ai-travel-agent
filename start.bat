@echo off
chcp 65001 >nul
echo ========================================
echo    智能出行助手 Agent - 快速启动
echo ========================================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.9+
    pause
    exit /b 1
)

REM 检查 .env 文件是否存在
if not exist .env (
    echo [警告] 未找到 .env 文件
    echo.
    echo 请按照以下步骤配置：
    echo 1. 复制 .env.example 为 .env
    echo 2. 编辑 .env 文件，填入你的 API Keys
    echo.
    echo 按任意键复制 .env.example...
    pause >nul
    copy .env.example .env
    echo.
    echo [提示] 已创建 .env 文件，请编辑后重新运行
    echo.
    pause
    exit /b 1
)

REM 检查依赖是否安装
echo [检查] 正在检查依赖包...
python -c "import langchain" >nul 2>&1
if errorlevel 1 (
    echo [提示] 依赖包未安装，正在安装...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
    echo [完成] 依赖安装成功
    echo.
)

REM 启动程序
echo [启动] 正在启动智能出行助手...
echo.
python main.py

pause
