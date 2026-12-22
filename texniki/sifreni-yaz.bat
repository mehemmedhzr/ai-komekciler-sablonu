@echo off
chcp 65001 >nul
rem Exchange şifrəsini Windows Credential Manager-ə yazır. Şifrə ekranda görünmür.
cd /d "%~dp0.."
python texniki\sifreni_yaz.py
echo.
pause
