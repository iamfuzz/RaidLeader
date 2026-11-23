@echo off
cd /d "%~dp0"
where python >nul 2>nul || (echo Python not found. Install Python 3.10+ from python.org ^(tick "Add to PATH"^) and try again. & pause & exit /b 1)
python -c "import pyperclip" >nul 2>nul || python -m pip install --quiet pyperclip
where pythonw >nul 2>nul && (start "" pythonw raidleader.py & exit /b)
start "" python raidleader.py
