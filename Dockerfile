# Vaihe 1: Rakennetaan frontend
FROM node:22-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci
COPY frontend/ .
RUN npm run build

# Vaihe 2: Python-backend ja staattiset tiedostot
FROM python:3.12-slim
WORKDIR /app

# Järjestelmäriippuvuudet PyMuPDF:lle
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmupdf-dev \
    && rm -rf /var/lib/apt/lists/*

# Python-riippuvuudet
COPY pyproject.toml ./
RUN pip install --no-cache-dir .

# Backend-koodi
COPY backend/ backend/

# Frontend-buildi
COPY --from=frontend /app/frontend/dist frontend/dist

# Datahakemisto
RUN mkdir -p data

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
