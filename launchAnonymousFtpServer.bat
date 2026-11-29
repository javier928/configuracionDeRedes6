@echo off
echo Hi.
powershell -NoProfile -Command "Write-Host 'Once launched, use mc (midnight commander) on the other computer to connect to this FTP server.' -Foreground Cyan"
echo Launching...
python -m pyftpdlib --directory c:\p\notebooks --write --port 2121