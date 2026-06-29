@echo off
echo =============================================
echo  Resume Engine — First-time Setup
echo =============================================
echo.

echo [1/4] Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (echo ERROR: pip install failed & pause & exit /b 1)

echo.
echo [2/4] Installing Playwright Chromium (for PDF rendering)...
playwright install chromium
if errorlevel 1 (echo ERROR: playwright install failed & pause & exit /b 1)

echo.
echo [3/4] Creating .env file...
if not exist .env (
    copy .env.example .env
    echo   Created .env — EDIT IT and add your ANTHROPIC_API_KEY
) else (
    echo   .env already exists, skipping.
)

echo.
echo [4/4] Creating output folder...
if not exist output mkdir output

echo.
echo =============================================
echo  Setup complete!
echo.
echo  Next steps:
echo    1. Edit .env and add your ANTHROPIC_API_KEY
echo    2. Run:  python resume.py generate
echo    3. Run:  python resume.py preview
echo    4. Run:  python resume.py update   (to add new stuff)
echo =============================================
pause
