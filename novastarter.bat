@echo off
set RESOURCES=C:\Users\%USERNAME%\AppData\Local\Programs\nova-pos-desktop\resources
set MARKER=%~dp0patched.txt

if exist "%MARKER%" goto BASLAT

echo Nova Coffee ilk kez ayarlaniyor, lutfen bekleyin...
cd /d "%RESOURCES%"
call npx asar extract app.asar app_extracted
powershell -Command "(Get-Content 'app_extracted\app\index.html') -replace 'const BACKEND_URL = \"backend.php\"', 'const BACKEND_URL = \"http://localhost:5000/\"' | Set-Content 'app_extracted\app\index.html'"
call npx asar pack app_extracted app.asar
echo done > "%MARKER%"
echo Ayarlama tamamlandi!
timeout /t 2

:BASLAT
start "" "%~dp0main.exe"
timeout /t 2
start "" "C:\Users\%USERNAME%\AppData\Local\Programs\nova-pos-desktop\NovaCoffeePOS.exe"