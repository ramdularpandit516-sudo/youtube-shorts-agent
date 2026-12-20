@echo off
cd /d "%~dp0"
python agent.py >> agent_log.txt 2>&1
echo [%date% %time%] Agent run complete >> agent_log.txt
