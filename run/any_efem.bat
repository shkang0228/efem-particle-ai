@echo off
chcp 65001 >nul
cd /d "%~dp0.."
python src\any_efem.py
if errorlevel 1 pause
