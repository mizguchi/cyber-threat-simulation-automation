@echo off
setlocal
cd /d "%~dp0"
python restore_marker_check.py --begin
if errorlevel 1 exit /b 1
python run_bas_simulation.py
if errorlevel 1 exit /b 1
python restore_marker_check.py
if errorlevel 1 exit /b 1
python plusinject_sim.py --safe-mode
if errorlevel 1 exit /b 1
echo [SUCCESS] Stage2 and PLUSINJECT lifecycle simulation completed.
exit /b 0
