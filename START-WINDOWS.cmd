@echo off
rem Starts this hackathon. Without Python it still opens the guide.
setlocal DisableDelayedExpansion
chcp 65001 >nul 2>&1
cd /d "%~dp0"
if not exist "%~dp0start\start.py" (
  echo.
  echo   This was started from inside the zip file, so the other files are missing.
  echo   Close this window, right-click the zip, choose "Extract All...", and start this file in the new folder.
  echo.
  if not defined HACKATHON_NO_PAUSE pause
  exit /b 2
)
set "UV="
for /f "delims=" %%U in ('where uv 2^>nul') do if not defined UV set "UV=%%U"
if not defined UV if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV=%USERPROFILE%\.local\bin\uv.exe"
rem uv may have to download Python first. Without internet that fails, and an installed Python is used instead.
if defined UV (
  call "%UV%" run --no-project --python 3.13 python -c "" 2>nul
  if not errorlevel 1 (
    "%UV%" run --no-project --python 3.13 python "%~dp0start\start.py"
    goto :done
  )
)
for %%P in ("py -3" "python") do (
  %%~P -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1
  if not errorlevel 1 (
    %%~P "%~dp0start\start.py"
    goto :done
  )
)
echo   Python was not found. It is free, and the start file needs it: install it from
echo   https://www.python.org/downloads/ with the suggested settings, then start this file again.
echo   You cannot install programs here? The guide opens now, and it says how to go on without the start file.
ver >nul
if not defined HACKATHON_NO_BROWSER start "" "%~dp0LEARN.docx"
:done
set "CODE=%ERRORLEVEL%"
echo.
if not defined HACKATHON_NO_PAUSE pause
exit /b %CODE%
