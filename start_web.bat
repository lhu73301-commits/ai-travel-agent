@echo off
chcp 65001 >nul
echo ========================================
echo    智能出行助手 - Web 版启动
echo ========================================
echo.

echo [检查] 正在检查依赖...
python -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo [安装] Flask 未安装，正在安装...
    pip install flask
)

echo.
echo [启动] 正在启动 Web 服务...
echo.
echo 访问地址: http://localhost:5000
echo 按 Ctrl+C 停止服务
echo.

python app.py

pause
