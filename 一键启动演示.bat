@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo 正在创建 Python 虚拟环境…
  py -3 -m venv .venv
  if errorlevel 1 goto error
)
echo 正在检查项目依赖…
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo 正在准备演示资料并启动网站…
".venv\Scripts\python.exe" main.py --demo
if errorlevel 1 goto error
goto end
:error
echo.
echo 启动失败。请确认已安装 Python 3.10+，并查看上方错误信息。
pause
:end
