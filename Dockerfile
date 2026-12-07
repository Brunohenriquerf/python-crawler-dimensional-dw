FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY sql/ ./sql/
COPY src/ ./src/
COPY tests/ ./tests/

ENTRYPOINT ["python", "-m", "src.pipeline"]
CMD ["--max-pages", "3", "--export-parquet"]
