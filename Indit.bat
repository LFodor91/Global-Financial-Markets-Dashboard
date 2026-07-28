@echo off
setlocal EnableExtensions
title Global Financial Markets Dashboard - Data Update
cd /d "%~dp0"

echo ============================================================
echo       GLOBAL FINANCIAL MARKETS DASHBOARD - DATA UPDATE
echo ============================================================
echo.

set "PYTHON_CMD="
set "VENV_PYTHON=%~dp0.venv\Scripts\python.exe"
set "SCRIPT_PATH=%~dp0scripts\downloader.py"
set "REQUIREMENTS_PATH=%~dp0requirements.txt"

REM ------------------------------------------------------------
REM Ellenőrizzük, hogy létezik-e a Python script
REM ------------------------------------------------------------
if not exist "%SCRIPT_PATH%" (
    echo [HIBA] Nem talalhato a Python script:
    echo %SCRIPT_PATH%
    echo.
    pause
    exit /b 1
)

REM ------------------------------------------------------------
REM Megkeressük a telepített Pythont
REM ------------------------------------------------------------
echo [1/5] Python ellenorzese...

py -3 --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=py -3"
    goto :PYTHON_FOUND
)

python --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=python"
    goto :PYTHON_FOUND
)

echo Python nem talalhato.
echo Automatikus telepites indul...
echo.

REM ------------------------------------------------------------
REM WinGet ellenőrzése
REM ------------------------------------------------------------
where winget >nul 2>&1
if errorlevel 1 (
    echo [HIBA] A WinGet nem talalhato ezen a gepen.
    echo.
    echo A Python automatikus telepitesehez Windows App Installer
    echo vagy kezi Python telepites szukseges.
    echo.
    echo Hivatalos oldal:
    echo https://www.python.org/downloads/windows/
    echo.
    pause
    exit /b 1
)

REM ------------------------------------------------------------
REM Python telepítése WinGettel
REM ------------------------------------------------------------
winget install --exact --id Python.Python.3.14 ^
    --accept-package-agreements ^
    --accept-source-agreements ^
    --silent

if errorlevel 1 (
    echo.
    echo [HIBA] A Python telepitese nem sikerult.
    echo Lehet, hogy rendszergazdai jogosultsag vagy internetkapcsolat szukseges.
    echo.
    pause
    exit /b 1
)

REM A friss PATH nem mindig jelenik meg ugyanabban a CMD ablakban.
REM Ezért ismert telepítési helyeken is megkeressük a Pythont.

for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do (
    if exist "%%D\python.exe" set "PYTHON_CMD=%%D\python.exe"
)

if not defined PYTHON_CMD (
    py -3 --version >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=py -3"
)

if not defined PYTHON_CMD (
    python --version >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python"
)

if not defined PYTHON_CMD (
    echo.
    echo [HIBA] A Python telepult, de ebben a CMD ablakban meg nem erheto el.
    echo Zarja be ezt az ablakot, majd inditsa el ujra az Indit.bat fajlt.
    echo.
    pause
    exit /b 1
)

:PYTHON_FOUND
echo Python megtalalva.
%PYTHON_CMD% --version
echo.

REM ------------------------------------------------------------
REM Virtuális környezet létrehozása
REM ------------------------------------------------------------
echo [2/5] Virtualis kornyezet ellenorzese...

if not exist "%VENV_PYTHON%" (
    echo Virtualis kornyezet letrehozasa...
    %PYTHON_CMD% -m venv "%~dp0.venv"

    if errorlevel 1 (
        echo.
        echo [HIBA] A virtualis kornyezet letrehozasa nem sikerult.
        echo.
        pause
        exit /b 1
    )
) else (
    echo A virtualis kornyezet mar letezik.
)

echo.

REM ------------------------------------------------------------
REM pip ellenőrzése és frissítése
REM ------------------------------------------------------------
echo [3/5] Csomagkezelo ellenorzese...

"%VENV_PYTHON%" -m ensurepip --upgrade >nul 2>&1
"%VENV_PYTHON%" -m pip install --upgrade pip

if errorlevel 1 (
    echo.
    echo [HIBA] A pip frissitese nem sikerult.
    echo Ellenorizze az internetkapcsolatot.
    echo.
    pause
    exit /b 1
)

echo.

REM ------------------------------------------------------------
REM Függőségek telepítése
REM ------------------------------------------------------------
echo [4/5] Szükséges Python csomagok telepitese...

if not exist "%REQUIREMENTS_PATH%" (
    echo [HIBA] Nem talalhato:
    echo %REQUIREMENTS_PATH%
    echo.
    pause
    exit /b 1
)

"%VENV_PYTHON%" -m pip install -r "%REQUIREMENTS_PATH%"

if errorlevel 1 (
    echo.
    echo [HIBA] Egy vagy tobb Python csomag telepitese nem sikerult.
    echo Ellenorizze az internetkapcsolatot es a fenti hibauzenetet.
    echo.
    pause
    exit /b 1
)

echo.

REM ------------------------------------------------------------
REM Downloader futtatása
REM ------------------------------------------------------------
echo [5/5] Piaci adatok letoltese...
echo.

"%VENV_PYTHON%" "%SCRIPT_PATH%"

if errorlevel 1 (
    echo.
    echo ============================================================
    echo [HIBA] A program futasa kozben hiba tortent.
    echo Keresse meg a fenti piros vagy hibara utalo uzenetet.
    echo ============================================================
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo        AZ ADATFRISSITES SIKERESEN BEFEJEZODOTT
echo ============================================================
echo.
echo A friss adatok a data mappaban talalhatok.
echo.

REM Ha automatikusan meg akarod nyitni a Power BI fájlt,
REM vedd ki a REM szot a kovetkezo ket sor elol:

REM if exist "%~dp0powerbi\Global Financial Markets.pbix" (
REM     start "" "%~dp0powerbi\Global Financial Markets.pbix"
REM )

pause
exit /b 0