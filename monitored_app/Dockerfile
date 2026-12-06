
FROM python:3.11-slim

WORKDIR /app

COPY monitored_app/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY monitored_app/ ./monitored_app/

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "monitored_app.main:app", "--host", "0.0.0.0", "--port", "8001"]
