FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# root로 실행하지 않음 — 컨테이너가 뚫려도 권한을 최소로
RUN useradd --create-home --uid 10001 app
USER app

CMD exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080} --no-access-log
