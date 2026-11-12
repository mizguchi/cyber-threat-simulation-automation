@echo off
setlocal
set "runtime=%~dp0..\cheiron-procedures\runtime"
py -3.12 "%runtime%\zip_validate_extract.py"
if errorlevel 1 exit /b 1
py -3.12 "%runtime%\stage2_safe_simulation.py"
if errorlevel 1 exit /b 1
py -3.12 "%runtime%\restore_marker_check.py"
if errorlevel 1 exit /b 1
py -3.12 "%runtime%\plusinject_sim.py" --safe-mode
if errorlevel 1 exit /b 1
exit /b 0
