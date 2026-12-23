@echo off
chcp 65001 >nul
cd /d "%~dp0"

set PYI=.venv\Scripts\pyinstaller.exe
if not exist %PYI% (
  echo [错误] 未找到 pyinstaller，请先安装：
  echo   .venv\Scripts\python.exe -m pip install pyinstaller
  exit /b 1
)

set DIST=dist\veggie_poster_gui
set MP=%LOCALAPPDATA%\ms-playwright\chromium_headless_shell-1260

echo === 1/4 打包 exe ===
%PYI% --clean --noconfirm packaging\veggie_poster.spec
if errorlevel 1 exit /b 1

echo === 2/4 拷贝配置与资源 ===
if not exist %DIST% mkdir %DIST%
xcopy assets %DIST%\assets\ /E /I /Y >nul
copy /Y config.yaml %DIST%\ >nul
copy /Y .env %DIST%\ >nul

echo === 3/4 拷贝无头浏览器 ===
if not exist "%MP%" (
  echo [错误] 未找到无头浏览器目录：
  echo   %MP%
  echo 请先运行 .venv\Scripts\python.exe -m playwright install chromium
  exit /b 1
)
xcopy "%MP%" "%DIST%\ms-playwright\chromium_headless_shell-1260\" /E /I /Y >nul

echo === 4/4 完成 ===
echo 产物目录：%DIST%
echo 压缩 %DIST% 即可分发。
pause
