@echo off
chcp 65001 >nul
cd /d "%~dp0.."
python src\snow.py
if errorlevel 1 pause
