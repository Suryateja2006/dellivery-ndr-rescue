# Run tests with coverage (Windows PowerShell)

Write-Host "Running tests..." -ForegroundColor Green
pytest

Write-Host ""
Write-Host "Coverage report generated: htmlcov/index.html" -ForegroundColor Green
