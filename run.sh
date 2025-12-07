# ===========================================
# run.sh
# Helper script to run locally
# ===========================================
#!/bin/bash

if [ -d "venv" ]; then
    source venv/bin/activate
fi

if [ ! -f .env ]; then
    echo "❌ .env file not found! Copy .env.example to .env and fill in your values."
    exit 1
fi

if ! docker ps | grep -q techpulse-db; then
    echo "🐘 Starting PostgreSQL..."
    docker-compose up -d
    sleep 3
fi

# Run the application
echo "🚀 Starting TechPulse..."
python main.py
