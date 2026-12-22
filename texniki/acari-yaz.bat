@echo off
chcp 65001 >nul
rem Redmine API açarını Windows Credential Manager-ə yazır. Açar ekranda görünmür.
cd /d "%~dp0.."
python texniki\acari_yaz.py
echo.
pause
