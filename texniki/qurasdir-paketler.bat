@echo off
chcp 65001 >nul
rem Python paketlərini quraşdırır: texniki\paketler-də .whl varsa İNTERNETSİZ, yoxdursa PyPI-dan.
rem Tələb: Python 3.13, 64-bit (Windows).
cd /d "%~dp0.."

python --version >nul 2>&1
if errorlevel 1 (
  echo XƏTA: Python tapılmadı. Python 3.13 ^(64-bit^) quraşdırın və "Add python.exe to PATH" seçin.
  pause
  exit /b 1
)

python -c "import sys,struct; sys.exit(0 if sys.version_info[:2]==(3,13) and struct.calcsize('P')==8 else 1)"
if errorlevel 1 (
  echo XƏTA: Paketlər Python 3.13 64-bit üçündür. Bu kompüterdəki versiya:
  python --version
  pause
  exit /b 1
)

if exist "texniki\paketler\*.whl" (
  echo Paketlər texniki\paketler-dən quraşdırılır ^(internet istifadə olunmur^)...
  python -m pip install --no-index --find-links texniki\paketler -r texniki\poct\requirements.txt
) else (
  echo texniki\paketler-də .whl yoxdur - paketlər PyPI-dan yüklənir ^(internet lazımdır^)...
  python -m pip install -r texniki\poct\requirements.txt
)
if errorlevel 1 (
  echo.
  echo XƏTA: quraşdırma alınmadı. Yuxarıdakı mesajı quraşdıran şəxsə göndərin.
  pause
  exit /b 1
)

echo.
echo Yoxlanılır...
python texniki\poct\test_poct.py
echo.
echo Hazırdır.
pause
