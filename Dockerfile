FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    mosquitto-clients \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/

WORKDIR /app/src

# Expose MQTT and control API ports
EXPOSE 1883 8085

# Default command: run simulator (broker expected separately via docker-compose)
CMD ["python", "main.py", "--broker", "mosquitto", "--api-port", "8085"]
