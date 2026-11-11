@echo off
setlocal
set "bas_target=%TEMP%\toughprogress_bas"
if not exist "%bas_target%" mkdir "%bas_target%"
if errorlevel 1 exit /b 1
for %%F in (zip_validate_extract.py stage2_safe_simulation.py restore_marker_check.py plusinject_sim.py TestDllRunner.exe test.dll) do (
  if not exist "%~dp0runtime\%%F" (
    echo Missing source file: %%F
    exit /b 1
  )
  copy /Y "%~dp0runtime\%%F" "%bas_target%\%%F" >nul
  if errorlevel 1 exit /b 1
)
echo Deployed execution modules to "%bas_target%"
echo Run as the same Windows account used by the CHEIRON Agent.
exit /b 0
