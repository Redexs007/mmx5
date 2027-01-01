@echo off
cd /d "%~dp0"
py -3.12 -m pip install -r launcher\requirements.txt pyinstaller || goto erro
py -3.12 -m PyInstaller --noconfirm --onefile --collect-all py7zr --hidden-import pyxdelta --windowed --python-option "X utf8" --name MegaManX5-Launcher --paths launcher --add-data "%cd%\launcher\assets;assets" --distpath . --workpath build-exe --specpath build-exe launcher\launcher.py || goto erro
echo Pronto: MegaManX5-Launcher.exe
pause
exit /b 0
:erro
echo Falhou. Copie a mensagem acima.
pause
exit /b 1
