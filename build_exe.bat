@echo off
rem Builds dist\carscraper.exe  (Chrome must be installed on the machine that runs it)
pyinstaller --onefile --windowed --name carscraper main.py
