@echo off
chcp 65001 >nul
echo ========================================
echo   掼蛋游戏系统 - 快速启动
echo ========================================
echo.

cd /d %~dp0

echo [正在] 激活虚拟环境...
call venv\Scripts\activate.bat

echo [正在] 启动服务器...
echo.
echo 访问地址：
echo   本机：http://127.0.0.1:5000
echo   局域网：http://%LOCAL_IP%:5000
echo.
echo 按 Ctrl+C 可停止服务
echo ========================================
echo.

python app.py

pause
