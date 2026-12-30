from fastapi import APIRouter, Depends, Request

from clients.cache import translation_cache
from clients.gemini import gemini_client
from clients.rate_limiter import RateLimiter, rate_limiter
from core.config import settings
from core.envelope import SuccessResponse
from core.exceptions import RateLimitExceededError
from models.schemas import (
    HealthData,
    LongTranslateResponse,
    TranslateRequest,
    TranslateResponse,
)
from services.translate import TranslateService

router = APIRouter()


def get_translate_service() -> TranslateService:
    return TranslateService(gemini_client, translation_cache)


def get_rate_limiter() -> RateLimiter:
    return rate_limiter


def client_ip(request: Request) -> str:
    # 프록시 뒤에서는 request.client.host가 프록시 IP라 모든 요청이 한도를 함께 씁니다.
    # X-Forwarded-For는 클라이언트가 앞부분을 위조할 수 있으므로, 프록시가 붙인 마지막 값만 믿습니다.
    if settings.TRUST_X_FORWARDED_FOR:
        forwarded = request.headers.get("x-forwarded-for", "")
        last = forwarded.split(",")[-1].strip()
        if last:
            return last
    return request.client.host if request.client else "unknown"


async def enforce_rate_limit(request: Request, limiter: RateLimiter = Depends(get_rate_limiter)) -> None:
    client_id = client_ip(request)
    retry_after = await limiter.hit(client_id)
    if retry_after is not None:
        raise RateLimitExceededError(
            f"요청이 너무 많습니다. {retry_after}초 후 다시 시도해주세요.", retry_after
        )


# /health와 /styles는 I/O가 없어 동기(def)로 둡니다 — FastAPI가 스레드풀에서 실행합니다.
# Redis/Gemini를 부르는 라우트와 의존성은 async def이고, 그 안에서는 동기 블로킹 호출을
# 하면 안 됩니다. 하나라도 있으면 이벤트 루프가 멈춰 모든 요청이 함께 멈춥니다.
@router.get("/health", response_model=SuccessResponse[HealthData])
def health_check():
    data = HealthData(status="ok", api_key_configured=gemini_client.is_configured)
    return SuccessResponse(data=data)


@router.get("/styles", response_model=SuccessResponse[dict[str, str]])
def list_styles(service: TranslateService = Depends(get_translate_service)):
    return SuccessResponse(data=service.list_styles())


# Gemini를 호출하는 엔드포인트에만 제한을 겁니다. 캐시 hit도 횟수에 포함됩니다 —
# 제한은 서비스 레이어(캐시 조회)보다 앞에서 걸리기 때문입니다.
@router.post(
    "/translate",
    response_model=SuccessResponse[TranslateResponse],
    dependencies=[Depends(enforce_rate_limit)],
)
async def translate(req: TranslateRequest, service: TranslateService = Depends(get_translate_service)):
    candidates = await service.translate(req.text, req.target_lang, req.style)
    data = TranslateResponse(candidates=candidates, style=req.style)
    return SuccessResponse(data=data)


@router.post("/translate/long", response_model=SuccessResponse[LongTranslateResponse])
async def translate_long(req: TranslateRequest, service: TranslateService = Depends(get_translate_service)):
    translation = await service.translate_long(req.text, req.target_lang, req.style)
    data = LongTranslateResponse(translation=translation, style=req.style)
    return SuccessResponse(data=data)
