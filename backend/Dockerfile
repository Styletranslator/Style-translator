# Cloud Run용 백엔드 이미지. 빌드: cd backend && docker build --platform linux/amd64 -t style-translator-backend .
# Cloud Run은 amd64에서 실행됩니다. Apple Silicon Mac에서 --platform 없이 빌드하면 arm64 이미지가 되어 Cloud Run에서 뜨지 않습니다.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LOG_FORMAT=json

WORKDIR /app

# 의존성 레이어를 소스보다 먼저 두어, 소스만 바뀌면 pip install을 다시 하지 않습니다.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd --create-home --uid 10001 app
USER app

# Cloud Run이 PORT를 주입합니다 (기본 8080). 요청 로그는 Cloud Run이 남기므로 액세스 로그는 끕니다.
# exec로 uvicorn을 PID 1로 띄워 종료 신호(SIGTERM)를 직접 받게 합니다.
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080} --no-access-log"]
