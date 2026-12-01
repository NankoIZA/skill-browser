@echo off
rem Creates a "Skill Browser" shortcut on your desktop that opens this folder's copy.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d='%~dp0'.TrimEnd('\'); $ws=New-Object -ComObject WScript.Shell; $s=$ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Skill Browser.lnk')); $s.TargetPath=(Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'); $s.Arguments='-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File \"'+(Join-Path $d 'launch.ps1')+'\"'; $s.WorkingDirectory=$d; $e=@(\"${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe\",\"$env:ProgramFiles\Google\Chrome\Application\chrome.exe\") | Where-Object { Test-Path $_ } | Select-Object -First 1; if($e){$s.IconLocation=$e+',0'}; $s.WindowStyle=7; $s.Save()"
echo Done: "Skill Browser" shortcut created on the desktop.
pause
