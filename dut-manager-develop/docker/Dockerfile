FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install minimal dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    telnet \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python packages
COPY docker/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy entire dut-manager directory
COPY *.py /app/
COPY dut_configs/ /app/dut_configs/

# Expose port
EXPOSE 8899

# Run the application
CMD ["python", "dut_main.py"]
