FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Expose port (default FastAPI/Uvicorn port)
EXPOSE 11002

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "11002"]
