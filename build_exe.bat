@echo off
rem Builds dist\carscraper.exe  (Chrome must be installed on the machine that runs it)
rem --add-data bundles the assets\ icons into the exe
pyinstaller --onefile --windowed --name carscraper --add-data "assets;assets" main.py
