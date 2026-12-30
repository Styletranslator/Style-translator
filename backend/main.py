from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import settings
from core.logging_config import setup_logging

# 아래 모듈들이 import 시점에 남기는 로그(캐시·rate limiter 활성화 여부 등)도 같은 형식으로 찍히도록 먼저 설정합니다.
setup_logging(settings.LOG_FORMAT)

from api.routes import router  # noqa: E402
from clients.redis_client import redis_client  # noqa: E402
from core.error_handlers import register_exception_handlers  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # 캐시와 rate limiter가 함께 쓰는 Redis 연결 풀을 서버 종료 시 닫습니다.
    if redis_client is not None:
        await redis_client.aclose()


app = FastAPI(title="스타일 번역 API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
register_exception_handlers(app)
