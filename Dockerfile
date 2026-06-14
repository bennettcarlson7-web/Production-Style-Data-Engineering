FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-lite.txt ./requirements-lite.txt
RUN pip install --no-cache-dir -r requirements-lite.txt

COPY src ./src
COPY validation ./validation

CMD ["python", "-m", "src.etl"]
