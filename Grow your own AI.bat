@echo off
title Graftling
if "%GRAFTLING_HOME%"=="" set "GRAFTLING_HOME=%USERPROFILE%\.graftling"
if not exist "%GRAFTLING_HOME%\env\Scripts\python.exe" (
  echo Graftling isn't set up yet. Follow "Try it" in README.md first.
  pause
  exit /b 1
)
echo Starting...
"%GRAFTLING_HOME%\env\Scripts\python.exe" "%~dp0app\make.py" %*
if errorlevel 1 pause
