@echo off
rem Install USBWatch for the current user: copy the exe, create Desktop + Start Menu
rem shortcuts, and register it in "Installed apps". Run AFTER build.bat. No admin needed.
setlocal
cd /d "%~dp0"

rem The exe can be in dist\ (project folder) or next to this script (copied to another PC).
set "SRC="
if exist "dist\USBWatch.exe" set "SRC=dist\USBWatch.exe"
if not defined SRC if exist "USBWatch.exe" set "SRC=USBWatch.exe"
if not defined SRC (
  echo USBWatch.exe topilmadi. Avval build.bat ni ishga tushiring yoki
  echo USBWatch.exe ni install.bat bilan bir papkaga qo'ying.
  exit /b 1
)

set "APPDIR=%LOCALAPPDATA%\Programs\USBWatch"
set "EXE=%APPDIR%\USBWatch.exe"
rem The icon is embedded in USBWatch.exe (build.bat --icon), so shortcuts never depend on
rem a separate .ico file being copied along.
set "ICON=%EXE%,0"
set "SM=%APPDATA%\Microsoft\Windows\Start Menu\Programs\USBWatch.lnk"
set "DT=%USERPROFILE%\Desktop\USBWatch.lnk"

echo === Fayllarni ko'chirish: %APPDIR% ===
if not exist "%APPDIR%" mkdir "%APPDIR%"
copy /y "%SRC%" "%EXE%" >nul || (
  echo USBWatch.exe ni nusxalab bo'lmadi. Dastur ishlab tursa, tray'dan chiqib qayta urining.
  exit /b 1
)
if exist "uninstall.bat" copy /y "uninstall.bat" "%APPDIR%\uninstall.bat" >nul

echo === Yorliqlar (Desktop + Start Menu) ===
powershell -NoProfile -Command ^
  "$w=New-Object -ComObject WScript.Shell;" ^
  "foreach($p in @('%DT%','%SM%')){ $s=$w.CreateShortcut($p); $s.TargetPath='%EXE%';" ^
  " $s.IconLocation='%ICON%'; $s.WorkingDirectory='%APPDIR%'; $s.Description='USBWatch'; $s.Save() }"

echo === "O'rnatilgan ilovalar" ro'yxatiga qo'shish ===
set "KEY=HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\USBWatch"
reg add "%KEY%" /v DisplayName /t REG_SZ /d "USBWatch" /f >nul
reg add "%KEY%" /v DisplayIcon /t REG_SZ /d "%ICON%" /f >nul
reg add "%KEY%" /v DisplayVersion /t REG_SZ /d "2.0.0" /f >nul
reg add "%KEY%" /v Publisher /t REG_SZ /d "USBWatch" /f >nul
reg add "%KEY%" /v InstallLocation /t REG_SZ /d "%APPDIR%" /f >nul
reg add "%KEY%" /v UninstallString /t REG_SZ /d "\"%APPDIR%\uninstall.bat\"" /f >nul
reg add "%KEY%" /v NoModify /t REG_DWORD /d 1 /f >nul
reg add "%KEY%" /v NoRepair /t REG_DWORD /d 1 /f >nul

rem Make Explorer redraw the new shortcut icons instead of showing a cached blank one.
ie4uinit.exe -show >nul 2>nul

echo.
echo DONE: USBWatch o'rnatildi.
echo  - Desktop yorlig'i: %DT%
echo  - Start menyu: USBWatch
echo  - Sozlamalar ^> Ilovalar ^> O'rnatilgan ilovalar ^> USBWatch
endlocal
