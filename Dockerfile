FROM python:3.12-slim

WORKDIR /app

# Dependências do sistema
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código
COPY . .

# PYTHONPATH garante que `from app.xxx import ...` funcione de qualquer lugar
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Porta padrão da API
EXPOSE 8000
