@echo off
if exist "%~dp0AlienSandboxController.exe" (
  start "" "%~dp0AlienSandboxController.exe" %*
  exit /b
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start_controller.ps1" %*
if errorlevel 1 pause
