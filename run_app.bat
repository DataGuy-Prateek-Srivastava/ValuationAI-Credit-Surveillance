@echo off
if not exist .venv (
    echo [ERROR] Virtual environment (.venv) not found.
    echo Please run setup.bat first to configure the environment!
    pause
    exit /b
)
echo [INFO] Activating virtual environment and launching Streamlit...
call .venv\Scripts\activate.bat
streamlit run app.py
pause
