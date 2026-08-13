FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy and install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

# Environment variables
ENV APP_PORT=8500
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_PORT=8500
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0

EXPOSE 8500

CMD ["streamlit", "run", "streamlit_app/app.py", "--server.port=8500", "--server.address=0.0.0.0", "--server.headless=true"]
