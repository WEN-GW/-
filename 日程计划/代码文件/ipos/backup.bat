@echo off
cd /d "%~dp0"
if not exist data\backup mkdir data\backup
set d=%date:~0,4%%date:~5,2%%date:~8,2%
copy /Y data\ipos.db "data\backup\ipos-%d%.db"
echo 已备份到 data\backup\ipos-%d%.db
