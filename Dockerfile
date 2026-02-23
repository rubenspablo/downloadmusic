FROM python:3.11-slim

WORKDIR /app

# dependências básicas (úteis pra libs comuns)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1
ENV PORT=8000

EXPOSE 8000

# Opção A: FastAPI (se você tiver uvicorn e um objeto "app" no main.py)
# CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

# Opção B: Script que já sobe o servidor (Flask com app.run, etc)
CMD ["python", "main.py"]