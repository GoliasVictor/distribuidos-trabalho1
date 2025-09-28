FROM python:3.10-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY client/ ./client/
COPY config.yaml .

# Create logs directory
RUN mkdir -p logs

# Default command (can be overridden)
CMD ["python", "client/client.py", "--load", "medium", "--duration", "300"]