@echo off
cd /d "%~dp0\.."

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" src\main.py
) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
        py src\main.py
    ) else (
        python src\main.py
    )
)
echo Pro ukonceni zmacknete libovolnou klavesu...
pause >nul