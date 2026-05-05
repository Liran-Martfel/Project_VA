FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY services/telegram_webhook /app/services/telegram_webhook
COPY cloud /app/cloud

ENV PORT=8080
EXPOSE 8080

CMD ["python", "-m", "uvicorn", "services.telegram_webhook.main:app", "--host", "0.0.0.0", "--port", "8080"]

