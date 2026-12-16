@echo off
REM ---------------------------------------------------------------------
REM  E-Commerce Customer Behavior - one-click launcher for Windows
REM  Everything a new user needs: virtual environment, packages, data,
REM  trained models and finally the app itself.
REM ---------------------------------------------------------------------
setlocal
cd /d "%~dp0"

echo.
echo ============================================================
echo   E-Commerce Customer Behavior
echo ============================================================
echo.

REM 1. Find Python
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python was not found on this computer.
    echo         Install Python 3.10 or newer from https://python.org
    echo         and tick "Add Python to PATH", then run this file again.
    echo.
    pause
    exit /b 1
)

REM 2. Create the virtual environment on first run
if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Setting up a private Python environment ^(first run only^)...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Could not create the virtual environment.
        pause
        exit /b 1
    )
    echo      Done.
    echo.
)

REM 3. Install the packages
echo [2/4] Checking the required packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
".venv\Scripts\python.exe" -m pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [ERROR] Could not install the packages. Check your internet connection.
    pause
    exit /b 1
)
echo      Done.
echo.

REM 4. Download the data and train the models if anything is missing
set "NEEDS_SETUP=0"
if not exist "backend\models\buy_chance.joblib" set "NEEDS_SETUP=1"
if not exist "backend\models\return_risk.joblib" set "NEEDS_SETUP=1"
if not exist "backend\results\insights.json" set "NEEDS_SETUP=1"
if not exist "backend\data\clean\retail_sample.csv.gz" set "NEEDS_SETUP=1"

if "%NEEDS_SETUP%"=="1" (
    echo [3/4] First run: preparing the data and training the models.
    echo       This takes a few minutes. Please wait...
    echo.
    if not exist "backend\data\raw\online_retail.xlsx" (
        if not exist "backend\data\raw\online_retail.csv" (
            ".venv\Scripts\python.exe" backend\scripts\download_data.py
            if errorlevel 1 (
                echo [ERROR] Could not download the datasets.
                pause
                exit /b 1
            )
        )
    )
    ".venv\Scripts\python.exe" backend\data_prep.py
    if errorlevel 1 (
        echo [ERROR] Data preparation failed.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" backend\train.py
    if errorlevel 1 (
        echo [ERROR] Training failed.
        pause
        exit /b 1
    )
    echo.
) else (
    echo [3/4] Models and data are ready.
    echo.
)

REM 5. Start the app
echo [4/4] Starting the app. Your browser will open in a moment...
echo.
".venv\Scripts\python.exe" launcher.py
if errorlevel 1 (
    echo.
    echo [ERROR] The app stopped unexpectedly. See the messages above.
    pause
    exit /b 1
)
endlocal
