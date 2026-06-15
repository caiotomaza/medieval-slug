@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
    echo Criando ambiente virtual...
    py -3 -m venv .venv || python -m venv .venv
)
call .venv\Scripts\activate.bat
python -c "import pygame" 2>nul || (
    echo Instalando dependencias...
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
)
python main.py
endlocal
