@echo off
setlocal
where py >nul 2>nul
if errorlevel 1 goto testar_python
py -3.14 -c "from compression import zstd; import tkinter" >nul 2>nul
if errorlevel 1 goto testar_python
py -3.14 "%~dp0instalar.py"
if errorlevel 1 pause
exit /b

:testar_python
where python >nul 2>nul
if errorlevel 1 goto python_ausente
python -c "from compression import zstd; import tkinter" >nul 2>nul
if errorlevel 1 goto python_ausente
python "%~dp0instalar.py"
if errorlevel 1 pause
exit /b

:python_ausente
echo Instale o Python 3.14 para Windows com Tkinter.
echo https://www.python.org/downloads/windows/
pause
exit /b 1
