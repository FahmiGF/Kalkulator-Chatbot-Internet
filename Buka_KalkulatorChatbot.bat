@echo off
title Kalkulator Chatbot AI
color 0B
chcp 65001 >nul

echo ===============================================================================
echo                💬 SELAMAT DATANG DI KALKULATOR CHATBOT 💬
echo              Kalkulator Pintar Berbasis Chatbot & GUI Python
echo ===============================================================================
echo.

cd /d "%~dp0"
if exist "kalkulator-chatbot" (
    cd kalkulator-chatbot
)

echo [INFO] Memeriksa environment Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python tidak ditemukan di PATH! Silakan install Python 3.8+.
    pause
    exit /b 1
)

echo [INFO] Menjalankan Kalkulator Chatbot...
python app.py

pause
