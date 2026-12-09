@echo off
rem Extracts all San6WPK image assets into the San6WPK_images folder next to this file.
rem Change GAME if the game is installed somewhere else.
set GAME=D:\SteamLibrary\steamapps\common\San6WPK
cd /d "%~dp0"
where py >nul 2>nul && (py -3 san6_extract_images.py "%GAME%" "%~dp0San6WPK_images" %* & goto end)
where python >nul 2>nul && (python san6_extract_images.py "%GAME%" "%~dp0San6WPK_images" %* & goto end)
echo Python 3 was not found. Install it from https://www.python.org/downloads/ (tick "Add python.exe to PATH").
:end
pause
