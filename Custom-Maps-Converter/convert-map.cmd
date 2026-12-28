@echo off
rem Converts a Slopesmith map for ReTricky (and OpenTricky). See README.md in this folder.
rem
rem   Drag the map's .snowknife.zip (Slopesmith: Export) onto this file.
rem
rem   If this folder is inside your ReTricky folder, the game is found on its own and the
rem   map goes straight into ReTricky's mods\maps. Otherwise you are asked once for
rem   ReTricky's folder or your disc image.
rem
rem   Needs Python 3 (python.org) with numpy and Pillow (installed here if missing).
rem   Your game's files are only read, never changed.
setlocal
set "HERE=%~dp0"
set "OUT=%HERE%output\mods\maps"
set "GAME="
if exist "%HERE%xbox\gari.big" set "GAME=--xbox "%HERE%xbox""

if "%~1"=="" goto usage

rem Python: the py launcher, then python on the PATH, then MSYS2's.
set "PY="
py -3 -c "import sys" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info[0] != 3)" >nul 2>&1 && set "PY=python"
if not defined PY if exist "C:\msys64\ucrt64\bin\python.exe" set "PY="C:\msys64\ucrt64\bin\python.exe""
if not defined PY goto nopython

%PY% -c "import numpy, PIL" >nul 2>&1 && goto havelibs
echo numpy and Pillow are needed: installing them for this Python...
%PY% -m pip install --user numpy pillow
%PY% -c "import numpy, PIL" >nul 2>&1 || goto nolibs
:havelibs

echo Converting. This takes about half a minute.
echo.
%PY% "%HERE%converter\make_package.py" --auto "%OUT%" %GAME% %*
set ERR=%ERRORLEVEL%
echo.
if "%ERR%"=="0" echo Done. The map is in the folder shown after "package:" above.
if "%ERR%"=="0" echo If that is not in your ReTricky folder, copy the map's folder into ReTricky's mods\maps.
if not "%ERR%"=="0" echo The map could not be converted (%ERR%). See the messages above.
goto finish

:usage
echo Drag the map's .snowknife.zip onto this file.
echo See README.md in this folder.
set ERR=2
goto finish

:nopython
echo Python 3 was not found. Install it from https://www.python.org/downloads/
echo (tick "Add python.exe to PATH"), then run this again.
set ERR=4
goto finish

:nolibs
echo numpy and Pillow could not be installed. Try:  %PY% -m pip install numpy pillow
set ERR=5
goto finish

:finish
pause
exit /b %ERR%
