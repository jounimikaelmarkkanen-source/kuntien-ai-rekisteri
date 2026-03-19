#!/bin/bash
set -e
cd "$(dirname "$0")"
mkdir -p data data/pdfs

if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env from .env.example — please review settings"
fi

# Tarkista venv
if [ ! -d .venv ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
    .venv/bin/pip install -e .
    echo "Dependencies installed."
fi

echo "Starting Kuntien AI-rekisteri on http://localhost:8000"
.venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
