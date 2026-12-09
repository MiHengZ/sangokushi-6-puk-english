@echo off
rem Builds San6WPK_EN_Launcher.exe with the C# compiler that ships with Windows (.NET Framework 4).
cd /d "%~dp0"
set CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe
if not exist "%CSC%" set CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe
if not exist "%CSC%" (
  echo Could not find csc.exe. .NET Framework 4.x is required.
  pause
  exit /b 1
)
"%CSC%" /nologo /target:winexe /optimize+ /codepage:65001 /out:San6WPK_EN_Launcher.exe /r:System.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll San6WPK_EN_Launcher.cs
if errorlevel 1 (
  echo.
  echo Build FAILED. Please copy the messages above.
  pause
  exit /b 1
)
if not exist San6WPK_EN_Launcher.ini (
  > San6WPK_EN_Launcher.ini echo [Launcher]
  >> San6WPK_EN_Launcher.ini echo Language=en
  >> San6WPK_EN_Launcher.ini echo GameJP=San6WPK.exe
  >> San6WPK_EN_Launcher.ini echo GameEN=San6WPK_EN.exe
)
echo.
echo Built San6WPK_EN_Launcher.exe
echo.
echo Steam Launch Options line (already copied to the clipboard):
echo.
echo "%~dp0San6WPK_EN_Launcher.exe" %%command%%
echo "%~dp0San6WPK_EN_Launcher.exe" %%command%%| clip
echo.
echo In Steam: right-click the game, Properties, General, Launch Options, and paste it.
pause
