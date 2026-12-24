@echo off
cd /d "%~dp0"
py -m unittest -v test_selection test_vision test_tracker test_gridfit test_opening test_continuity test_chess
pause
