@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" goto install
where py.exe >nul 2>&1
if errorlevel 1 goto withpython
py -3.12 -m venv .venv
if not errorlevel 1 goto install
:withpython
python -c "import sys; sys.exit(sys.version_info[:2] != (3,12) or sys.maxsize <= 2**32)" || goto needpython
python -m venv .venv || goto fail
:install
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sys; sys.exit(sys.version_info[:2] != (3,12) or sys.maxsize <= 2**32)" || goto needpython
"%PY%" -m pip install --disable-pip-version-check -r requirements.txt || goto fail
"%PY%" -B -X utf8 build.py || goto fail
echo Ready. Double-click the new .exe file in this folder to start.
popd
exit /b 0
:needpython
echo Install 64-bit Python 3.12 for Windows and try again.
:fail
echo Setup failed. See the error above.
popd
pause
exit /b 1
