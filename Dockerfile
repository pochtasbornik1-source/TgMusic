FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Добавление корневой директории в путь поиска модулей для корректного импорта
ENV PYTHONPATH="/app"

EXPOSE 8000

# Передача управления единому uvicorn-серверу с поддержкой системной переменной PORT
CMD sh -c "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"