@echo off
echo Testing OpenAI Plagiarism Checker...
echo.

cd /d "%~dp0"
python test_openai_plagiarism.py

echo.
echo Test completed. Press any key to exit...
pause > nul