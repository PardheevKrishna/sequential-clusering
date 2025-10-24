# Quick Start Script for Sequential Clustering
# This script sets up the environment and runs the pipeline

Write-Host "================================" -ForegroundColor Cyan
Write-Host "Sequential Clustering Setup" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# Check Python
Write-Host "Checking Python installation..." -ForegroundColor Yellow
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Python not found! Please install Python 3.8+" -ForegroundColor Red
    exit 1
}

# Create virtual environment
Write-Host "`nCreating virtual environment..." -ForegroundColor Yellow
if (!(Test-Path "venv")) {
    python -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
} else {
    Write-Host "✓ Virtual environment already exists" -ForegroundColor Green
}

# Activate virtual environment
Write-Host "`nActivating virtual environment..." -ForegroundColor Yellow
.\venv\Scripts\Activate.ps1

# Upgrade pip
Write-Host "`nUpgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Install requirements
Write-Host "`nInstalling dependencies..." -ForegroundColor Yellow
Write-Host "(This may take several minutes, especially for PyTorch)" -ForegroundColor Cyan
pip install -r requirements.txt

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n✓ All dependencies installed successfully!" -ForegroundColor Green
} else {
    Write-Host "`nERROR: Failed to install dependencies" -ForegroundColor Red
    exit 1
}

# Create .env file if it doesn't exist
if (!(Test-Path ".env")) {
    Write-Host "`nCreating .env file..." -ForegroundColor Yellow
    Copy-Item .env.example .env
    Write-Host "✓ Created .env file" -ForegroundColor Green
}

Write-Host "`n================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Run the complete pipeline:" -ForegroundColor White
Write-Host "     python src/main.py" -ForegroundColor Cyan
Write-Host ""
Write-Host "  2. Or run individual steps:" -ForegroundColor White
Write-Host "     python src/data_collector.py        # Collect data" -ForegroundColor Cyan
Write-Host "     python src/embedding_generator.py   # Generate embeddings" -ForegroundColor Cyan
Write-Host "     python src/sequential_clustering.py # Cluster data" -ForegroundColor Cyan
Write-Host "     python src/excel_exporter.py        # Export to Excel" -ForegroundColor Cyan
Write-Host "     python src/app.py                   # Launch UI" -ForegroundColor Cyan
Write-Host ""
Write-Host "System Requirements:" -ForegroundColor Yellow
Write-Host "  - GPU highly recommended for embedding generation" -ForegroundColor White
Write-Host "  - At least 8GB RAM (16GB+ recommended)" -ForegroundColor White
Write-Host "  - ~5GB disk space for data and models" -ForegroundColor White
Write-Host ""
