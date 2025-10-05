FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY mqtt_bridge.py .
CMD ["uvicorn", "mqtt_bridge:app", "--host", "0.0.0.0", "--port", "5001"]
