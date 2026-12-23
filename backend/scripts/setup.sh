#!/bin/bash
# Setup script for backend

echo "Setting up backend..."

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env file - please configure it with your keys"
fi

# Generate encryption key
echo ""
echo "Generated Fernet key:"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

echo ""
echo "Setup complete! Next steps:"
echo "1. Configure .env with your API keys"
echo "2. Create database: createdb dellivery_ndr"
echo "3. Run migrations: alembic upgrade head"
echo "4. Start server: uvicorn app.main:app --reload"
