# setup.ps1
# Windows PowerShell installation & configuration script for ValuationAI (using Virtual Environment)

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host " ValuationAI - Environment Setup Script " -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan

# 1. Check Python version
Write-Host "`n[1/5] Checking Python environment..." -ForegroundColor Yellow
if (Get-Command python -ErrorAction SilentlyContinue) {
    $pythonVersion = python --version
    Write-Host "Found Python: $pythonVersion" -ForegroundColor Green
} else {
    Write-Error "Python is not installed or not in your system PATH. Please install Python 3.9+ and try again."
    Exit
}

# 2. Configure Virtual Environment (.venv)
Write-Host "`n[2/5] Setting up virtual environment..." -ForegroundColor Yellow
if (-not (Test-Path .venv)) {
    Write-Host "Creating virtual environment (.venv)..." -ForegroundColor Gray
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to create virtual environment."
        Exit
    }
    Write-Host "Virtual environment created successfully." -ForegroundColor Green
} else {
    Write-Host "Existing virtual environment (.venv) detected." -ForegroundColor Green
}

# Define local executable paths
$venvPip = Join-Path (Get-Location) ".venv\Scripts\pip.exe"
$venvPython = Join-Path (Get-Location) ".venv\Scripts\python.exe"
$venvPlaywright = Join-Path (Get-Location) ".venv\Scripts\playwright.exe"

# 3. Install package dependencies inside virtual environment
Write-Host "`n[3/5] Installing dependencies inside virtual environment..." -ForegroundColor Yellow
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to upgrade pip inside virtual environment."
    Exit
}

& $venvPip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to install Python packages in virtual environment."
    Exit
}
Write-Host "Python dependencies installed in (.venv) successfully." -ForegroundColor Green

# 4. Install Playwright Chromium headless driver inside virtual environment
Write-Host "`n[4/5] Initializing Playwright Chromium driver inside virtual environment..." -ForegroundColor Yellow
& $venvPlaywright install chromium
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to install Playwright browser drivers."
    Exit
}
Write-Host "Playwright Chromium configured inside (.venv) successfully." -ForegroundColor Green

# 5. Check/Configure environment variables (.env)
Write-Host "`n[5/5] Checking environment configurations..." -ForegroundColor Yellow
if (-not (Test-Path .env)) {
    Write-Host ".env file not found. Creating a template..." -ForegroundColor Gray
    $envContent = @"
# ValuationAI API Keys Configuration
# Add your Gemini API Key below
GEMINI_API_KEY=your_gemini_api_key_here
"@
    $envContent | Out-File -FilePath .env -Encoding utf8
    Write-Host "Created .env template. Please edit .env and insert your GEMINI_API_KEY." -ForegroundColor Magenta
} else {
    Write-Host ".env configuration file is present." -ForegroundColor Green
}

Write-Host "`n==============================================" -ForegroundColor Green
Write-Host " Setup Complete! " -ForegroundColor Green
Write-Host " To run the Streamlit app:  .venv\Scripts\streamlit.exe run app.py" -ForegroundColor Cyan
Write-Host " To run the automated tests: .venv\Scripts\pytest.exe test_workflow.py -v" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Green
