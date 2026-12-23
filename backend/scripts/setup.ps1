# Setup script for backend (Windows PowerShell)

Write-Host "Setting up backend..." -ForegroundColor Green

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Copy environment file
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "Created .env file - please configure it with your keys" -ForegroundColor Yellow
}

# Generate encryption key
Write-Host ""
Write-Host "Generated Fernet key:" -ForegroundColor Green
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

Write-Host ""
Write-Host "Setup complete! Next steps:" -ForegroundColor Green
Write-Host "1. Configure .env with your API keys"
Write-Host "2. Create database: createdb dellivery_ndr"
Write-Host "3. Run migrations: alembic upgrade head"
Write-Host "4. Start server: uvicorn app.main:app --reload"
