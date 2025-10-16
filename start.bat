@echo off
SETLOCAL ENABLEDELAYEDEXPANSION

REM Путь к корню проекта (где лежит этот start.bat)
set "ROOT=C:\Users\Admin\Desktop\archiv_zapros"
set "BACKEND=%ROOT%\backend"
set "VENV=%BACKEND%\venv"

echo.
echo ============================================
echo Запуск archiv_zapros (FastAPI + SQLite + Excel import)
echo Project root: %ROOT%
echo ============================================
echo.

REM 1) Создаём venv, если нет
if not exist "%VENV%\" (
    echo Creating virtual environment...
    python -m venv "%VENV%"
    if errorlevel 1 (
        echo ERROR: Failed to create venv. Ensure python is in PATH.
        pause
        exit /b 1
    )
) else (
    echo Virtual environment exists.
)

REM 2) Активируем venv
call "%VENV%\Scripts\activate.bat"
if errorlevel 1 (
    echo ERROR: Failed to activate venv.
    pause
    exit /b 1
)

REM 3) Обновляем pip и устанавливаем requirements
echo Upgrading pip...
python -m pip install --upgrade pip >nul 2>&1

if not exist "%BACKEND%\requirements.txt" (
    echo ERROR: requirements.txt not found in %BACKEND%
    pause
    exit /b 1
)

echo Installing requirements (may take a while)...
pip install -r "%BACKEND%\requirements.txt"
if errorlevel 1 (
    echo ERROR: Failed to install dependencies.
    pause
    exit /b 1
)

REM 4) Создаём .env если нет
if not exist "%ROOT%\.env" (
    echo Creating .env...
    echo DATABASE_URL=sqlite:///./backend/database.db > "%ROOT%\.env"
) else (
    echo .env already exists.
)

REM 5) Инициализация БД
echo Initializing DB (creating tables if needed)...
pushd "%BACKEND%"
python - <<PY
import os, sys
try:
    from importlib import import_module
    mod = import_module("app.database")
    if hasattr(mod, "init_db"):
        mod.init_db()
        print("DB initialized.")
    else:
        print("init_db not found in app.database")
except Exception as e:
    print("DB init failed:", e)
    sys.exit(1)
PY
popd

REM 6) Авто-импорт Excel (если есть файлы в backend\app\data)
echo Running Excel import (if any .xlsx in backend\app\data)...
pushd "%BACKEND%"
python - <<PY
import sys
try:
    from importlib import import_module
    imp = import_module("app.import_excel")
    if hasattr(imp, "import_all_files"):
        res = imp.import_all_files()
        print("Import result:", res)
    else:
        print("import_all_files not found in app.import_excel")
except Exception as e:
    print("Excel import failed:", e)
    # don't exit with error; we still want to start the server
PY
popd

REM 7) Открываем браузер
start "" "http://127.0.0.1:8000/requests"

REM 8) Запускаем uvicorn
echo Starting uvicorn...
cd /d "%BACKEND%"
echo ============================================
echo 🚀 Запуск uvicorn (FastAPI сервер)
echo ============================================
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

echo.
echo ❗ Сервер остановлен или произошла ошибка.
pause
ENDLOCAL
