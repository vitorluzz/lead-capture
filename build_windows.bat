@echo off
setlocal

set PLAYWRIGHT_BROWSERS_PATH=0

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install chromium

python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --windowed ^
  --name LeadCapture ^
  --add-data "config.yaml;." ^
  --collect-all customtkinter ^
  --collect-all numpy ^
  --collect-all pandas ^
  --collect-all openpyxl ^
  --collect-all playwright ^
  main.py

echo.
echo Build concluido. Arquivo: dist\LeadCapture.exe
pause
