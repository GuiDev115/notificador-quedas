FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY . .

RUN pip install --no-cache-dir --upgrade pip

EXPOSE 9000
CMD ["python", "notifier_server.py", "--host", "0.0.0.0", "--port", "9000"]
