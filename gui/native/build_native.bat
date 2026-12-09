@echo off
setlocal
cd /d "%~dp0"
set "VSDIR=C:\Program Files (x86)\Microsoft Visual Studio 14.0\VC"
if not exist "%VSDIR%\vcvars64.bat" (
  echo No se encontro Visual Studio 2015. Ajusta VSDIR en este script.
  exit /b 1
)
call "%VSDIR%\vcvars64.bat"
cl /nologo /LD /MT /O2 /D_CRT_SECURE_NO_WARNINGS /D_CRT_NONSTDC_NO_DEPRECATE ^
   /I"..\..\minilzo-2.09" ^
   xcom_lzo.c "..\..\minilzo-2.09\minilzo.c" /Fe:xcom_lzo.dll
if errorlevel 1 exit /b 1
echo Listo: %CD%\xcom_lzo.dll
endlocal
