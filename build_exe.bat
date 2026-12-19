@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0"

echo [1/3] Подготовка виртуального окружения сборки (.venv-build)...
if not exist ".venv-build\Scripts\python.exe" (
    python -m venv .venv-build
    if errorlevel 1 (
        echo Ошибка: не удалось создать venv. Убедитесь, что Python 3.11+ установлен и добавлен в PATH.
        pause
        exit /b 1
    )
)

echo [2/3] Установка зависимостей и PyInstaller...
".venv-build\Scripts\python.exe" -m pip install --upgrade pip
".venv-build\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (
    echo Ошибка установки зависимостей.
    pause
    exit /b 1
)

echo [3/3] Сборка dist\KgauDairyBI.exe...
".venv-build\Scripts\python.exe" build_exe.py
if errorlevel 1 (
    echo Ошибка сборки PyInstaller.
    pause
    exit /b 1
)

echo.
echo Сборка завершена успешно: %~dp0dist\KgauDairyBI.exe
pause
