# setup_and_run.ps1
Write-Host "Provenant: Initializing Backend and Frontend..." -ForegroundColor Green

Write-Host "Updating dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt

# Start backend in a new background job
Write-Host "Launching FastAPI Core (Port 8000)..." -ForegroundColor Cyan
Start-Job -ScriptBlock { 
    python -m uvicorn api:app --host 0.0.0.0 --port 8000 --reload
}

# Wait a moment for API to spin up
Start-Sleep -Seconds 3

# Start frontend
Write-Host "Launching Streamlit UI (Port 8501)..." -ForegroundColor Green
streamlit run app.py
