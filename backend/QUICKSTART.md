# Backend Quick Start Guide

## 1. Prerequisites

- Python 3.11+ installed
- PostgreSQL 14+ installed and running
- TMS API key (get from https://d2fx6o52qv8n2b.cloudfront.net)
- OpenAI API key (get from https://platform.openai.com)

## 2. Setup (5 minutes)

### Create virtual environment

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Generate encryption key

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copy the output (looks like: `gAAAAABh...`)

### Configure environment

```bash
copy .env.example .env  # Windows
# OR
cp .env.example .env    # Mac/Linux
```

Edit `.env` file:

```ini
# Database
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/dellivery_ndr

# TMS API
TMS_API_KEY=<your_tms_api_key>

# OpenAI API
OPENAI_API_KEY=<your_openai_api_key>

# Security (paste Fernet key from above)
ENCRYPTION_KEY=<your_generated_fernet_key>
SECRET_KEY=<any_long_random_string>
OPS_API_KEY=<your_chosen_dashboard_password>
```

### Create database

```bash
# Windows (PowerShell)
& "C:\Program Files\PostgreSQL\14\bin\createdb.exe" dellivery_ndr

# Mac/Linux
createdb dellivery_ndr
```

## 3. Run Server

```bash
uvicorn app.main:app --reload
```

Server will start at: **http://localhost:8000**

## 4. Test API

**Open browser:**
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

**Using curl:**

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "healthy",
  "environment": "development",
  "version": "1.0.0"
}
```

## 5. Next Steps

**Current Status:** Backend foundation complete (Milestone 3 in progress)

**What's working:**
- ✅ FastAPI server running
- ✅ Database models defined
- ✅ PII encryption/masking utilities
- ✅ Configuration management

**What's next (Milestone 3):**
- TMS API client with rate limiting
- NDR processor service
- Background polling job
- Webhook handler implementation

**To contribute:**
1. Read `backend/README.md` for project structure
2. Check `docs/architecture.md` for system design
3. Check `docs/database-schema.md` for data model
4. Check `docs/api-contracts.md` for API specifications

## Common Issues

### Issue: `ModuleNotFoundError: No module named 'app'`
**Solution:** Make sure you're in the `backend/` directory and virtual environment is activated.

### Issue: `Connection refused` to database
**Solution:** 
1. Check PostgreSQL is running: `psql -U postgres -l`
2. Verify DATABASE_URL in `.env` matches your PostgreSQL credentials

### Issue: `cryptography.fernet.InvalidToken` error
**Solution:** Generate a new Fernet key and update ENCRYPTION_KEY in `.env`

### Issue: Port 8000 already in use
**Solution:** 
```bash
# Use different port
uvicorn app.main:app --reload --port 8001
```

## Development Commands

```bash
# Run server
uvicorn app.main:app --reload

# Run tests (once implemented)
pytest

# Run tests with coverage
pytest --cov=app

# Format code
black app/

# Check code style
flake8 app/

# Type checking
mypy app/
```

## Support

- GitHub Issues: (TBD)
- Documentation: `docs/` folder
- Architecture: `docs/architecture.md`
- API Reference: http://localhost:8000/docs
