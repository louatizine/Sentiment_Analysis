FROM python:3.10-slim

WORKDIR /app

# install system deps (add curl and ca-certificates)
RUN apt-get update && apt-get install -y gcc libsndfile1 git curl ca-certificates && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py ./

EXPOSE 8000

ENV MODEL_NAME="tabularisai/multilingual-sentiment-analysis"

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
