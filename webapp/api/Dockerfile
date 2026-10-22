FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV PYTHONPATH=/app PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY webapp/api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY recsys ./recsys
COPY db ./db
COPY webapp/api/ ./
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
