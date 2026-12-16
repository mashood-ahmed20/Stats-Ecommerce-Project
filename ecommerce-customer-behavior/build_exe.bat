@echo off
REM ---------------------------------------------------------------------
REM  E-Commerce Customer Behavior - build a single Windows executable
REM  The result in dist_exe\ needs no Python on the target machine.
REM  Run run.bat at least once first so the models and results exist.
REM ---------------------------------------------------------------------
setlocal
cd /d "%~dp0"

if not exist "backend\models\buy_chance.joblib" (
    echo [ERROR] The models do not exist yet. Run run.bat once first.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] The virtual environment does not exist yet. Run run.bat once first.
    pause
    exit /b 1
)

echo Installing PyInstaller...
".venv\Scripts\python.exe" -m pip install --upgrade pyinstaller --quiet
if errorlevel 1 (
    echo [ERROR] Could not install PyInstaller.
    pause
    exit /b 1
)

echo.
echo Building the executable. This takes several minutes...
echo.

".venv\Scripts\python.exe" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --name EcommerceCustomerBehavior ^
    --distpath dist_exe ^
    --workpath build_tmp ^
    --specpath build_tmp ^
    --add-data "frontend\dist;frontend\dist" ^
    --add-data "backend\models;backend\models" ^
    --add-data "backend\results;backend\results" ^
    --collect-submodules sklearn ^
    --collect-submodules mlxtend ^
    --hidden-import uvicorn.logging ^
    --hidden-import uvicorn.loops.auto ^
    --hidden-import uvicorn.protocols.http.auto ^
    --hidden-import uvicorn.lifespan.on ^
    --hidden-import joblib ^
    --hidden-import pandas ^
    launcher.py

if errorlevel 1 (
    echo.
    echo [ERROR] The build failed. See the messages above.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   Done. The executable is in dist_exe\EcommerceCustomerBehavior.exe
echo   Note: it is large (often 200-400 MB) and the first launch
echo   can take 15-30 seconds while it unpacks.
echo   If the one-file build gives trouble, rebuild with
echo   --onedir instead and ship the folder as a zip.
echo ============================================================
pause
endlocal
