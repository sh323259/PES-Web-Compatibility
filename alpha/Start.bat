@echo off
setlocal
pushd "%~dp0" || exit /b 1
echo PES Web Compatibility Alpha - first start downloads dependencies.
echo See README_KO.md before continuing.
python launch.py
set "rc=%errorlevel%"
popd
if not "%rc%"=="0" pause
exit /b %rc%
