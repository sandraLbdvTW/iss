@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
"runtime\python.exe" "app.py" --browser %*
set "appExit=%ERRORLEVEL%"
popd
if not "%appExit%"=="0" pause
exit /b %appExit%
