@echo off
chcp 65001 >nul
cd /d "%~dp0.."
python src\studio.py
if errorlevel 1 pause
