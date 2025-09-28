FROM python:3.10-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY server/ ./server/
COPY config.yaml .

# Create logs directory
RUN mkdir -p logs

# Expose port (will be overridden by docker-compose)
EXPOSE 8081

# Run the server
CMD ["python", "server/server.py"]