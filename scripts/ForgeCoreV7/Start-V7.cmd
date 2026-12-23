@echo off
setlocal
if "%~1"=="" (
 echo Drag the extracted NightRegister project folder onto this file.
 pause
 exit /b 2
)
if not defined BLENDER_EXE set "BLENDER_EXE=%ProgramFiles%\Blender Foundation\Blender 4.3\blender.exe"
if not exist "%BLENDER_EXE%" (
 echo Set BLENDER_EXE to your installed Blender executable.
 pause
 exit /b 2
)
py -3 "%~dp0trial.py" "%~f1" "%LOCALAPPDATA%\ForgeCoreV7\BellTrial" --blender "%BLENDER_EXE%"
set "result=%ERRORLEVEL%"
if "%result%"=="0" start "" "%LOCALAPPDATA%\ForgeCoreV7\BellTrial\Bell.png"
pause
exit /b %result%
