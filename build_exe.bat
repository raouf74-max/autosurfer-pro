@echo off
REM Construit l'executable Windows autonome OtomatikSurferPro.exe
REM Prerequis : Python 3.10+ installe (https://www.python.org/downloads/)
echo.
echo === 1/2 Installation de PyInstaller ===
python -m pip install --upgrade pyinstaller
echo.
echo === 2/2 Construction de l'executable ===
python -m PyInstaller --noconfirm --onefile --windowed --name OtomatikSurferPro main.py
echo.
if exist dist\OtomatikSurferPro.exe (
    echo SUCCES : l'executable est dans dist\OtomatikSurferPro.exe
) else (
    echo ECHEC : consultez les messages ci-dessus.
)
pause
