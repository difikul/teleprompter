@echo off
echo === Teleprompter Build ===
echo.

pip install pyinstaller >nul 2>&1

echo Building Teleprompter.exe ...
pyinstaller --onefile --noconsole --add-data "teleprompter.html;." --name Teleprompter launcher.pyw

echo.
if exist "dist\Teleprompter.exe" (
    echo Build OK: dist\Teleprompter.exe
) else (
    echo Build FAILED
)
pause
