Write-Host "Creating Python virtual environment..."
python -m venv .venv

Write-Host "Activating virtual environment and installing dependencies..."
. .\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r synthetiguard-x\requirements.txt

Write-Host "Bootstrap complete. Run: uvicorn app.main:app --reload --port 8000"
