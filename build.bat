@echo off
echo Building Launcher.exe...

:: Activate your local Conda environment
call conda activate ./env

:: Run PyInstaller with all your settings saved
pyinstaller --noconfirm --onefile --windowed ^
    --icon="launcher.ico" ^
    --add-data="launcher.ico;." ^
    --name="Launcher" ^
    "launcher.py"

echo.
echo Build complete! Check the "dist" folder for Launcher.exe.
pause