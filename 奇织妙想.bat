@echo off
rem 双击这个文件就能打开「奇织妙想」窗口，不会带那个黑色的命令行窗口
cd /d "%~dp0"

where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw crochet_gui.py
    goto :eof
)

where pyw >nul 2>nul
if %errorlevel%==0 (
    start "" pyw crochet_gui.py
    goto :eof
)

echo.
echo 没找到 Python。装一个 Python 3.7 以上版本就能用了。
echo.
pause
