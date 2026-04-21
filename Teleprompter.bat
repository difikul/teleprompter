@echo off
chcp 65001 >nul
title Teleprompter

python --version >nul 2>&1
if errorlevel 1 (
    echo Python neni nainstalovany nebo neni v PATH.
    echo Stahnete ho z https://www.python.org/downloads/
    pause
    exit /b
)

echo.
echo   Teleprompter - server bezi
echo   Pro ukonceni zavri toto okno.
echo.
start "" http://localhost:8080/teleprompter.html
python -m http.server 8080
