FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p /app/media/students /app/staticfiles
RUN chmod +x /app/scripts/entrypoint.sh /app/scripts/entrypoint.prod.sh

EXPOSE 8000

ENTRYPOINT ["/app/scripts/entrypoint.sh"]
