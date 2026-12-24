"""core/config.py — 환경변수 파싱."""

from core.config import DEFAULT_ALLOWED_ORIGINS, parse_origins


def test_origins_default_to_local_frontend_when_unset():
    assert parse_origins(None) == DEFAULT_ALLOWED_ORIGINS == ["http://localhost:5173"]


def test_origins_default_when_blank():
    assert parse_origins("  ,  ") == DEFAULT_ALLOWED_ORIGINS


def test_origins_are_comma_separated_and_trimmed():
    raw = " https://a.vercel.app , http://localhost:5173 "
    assert parse_origins(raw) == ["https://a.vercel.app", "http://localhost:5173"]


def test_origins_drop_trailing_slash():
    # 브라우저가 보내는 Origin 헤더에는 끝 슬래시가 없어 그대로 두면 CORS가 막힙니다.
    assert parse_origins("https://a.vercel.app/") == ["https://a.vercel.app"]
