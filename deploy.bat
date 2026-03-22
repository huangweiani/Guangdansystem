@echo off
chcp 65001 >nul
echo ========================================
echo   掼蛋游戏系统 - 一键部署脚本
echo ========================================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.8+
    echo 下载地址：https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [✓] Python 已安装
python --version
echo.

REM 检查虚拟环境
if not exist "venv" (
    echo [正在] 创建虚拟环境...
    python -m venv venv
    if errorlevel 1 (
        echo [错误] 创建虚拟环境失败
        pause
        exit /b 1
    )
    echo [✓] 虚拟环境创建成功
) else (
    echo [✓] 虚拟环境已存在
)
echo.

REM 激活虚拟环境并安装依赖
echo [正在] 安装依赖包...
call venv\Scripts\activate.bat
pip install -r requirements.txt -q
if errorlevel 1 (
    echo [错误] 安装依赖失败
    pause
    exit /b 1
)
echo [✓] 依赖包安装完成
echo.

REM 检查数据库
if not exist "guandan.db" (
    echo [提示] 数据库不存在，首次运行将自动创建
) else (
    echo [✓] 数据库文件存在
)
echo.

REM 获取本机 IP 地址
echo 正在获取网络信息...
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do (
    for %%b in (%%a) do (
        set LOCAL_IP=%%b
        goto :got_ip
    )
)
:got_ip
echo.

echo ========================================
echo   部署完成！
echo ========================================
echo.
echo 本地访问地址：http://127.0.0.1:5000
echo 局域网访问地址：http://%LOCAL_IP%:5000
echo.
echo 按 Ctrl+C 可停止服务
echo.
echo [正在] 启动服务器...
echo.

REM 启动应用
python app.py

pause
