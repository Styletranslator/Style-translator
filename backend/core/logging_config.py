import json
import logging

TEXT_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


class JsonFormatter(logging.Formatter):
    """Cloud Logging용 한 줄 JSON. severity 필드로 레벨을 인식합니다.

    시각은 넣지 않습니다 — Cloud Logging이 수신 시각을 붙입니다.
    스택트레이스는 message 뒤에 붙여야 Error Reporting이 인식합니다.
    """

    def format(self, record: logging.LogRecord) -> str:
        message = record.getMessage()
        if record.exc_info:
            message += "\n" + self.formatException(record.exc_info)
        return json.dumps(
            {"severity": record.levelname, "message": message, "logger": record.name},
            ensure_ascii=False,
        )


def setup_logging(log_format: str) -> None:
    # 기본값 stderr (기존 basicConfig와 같음). Cloud Run은 stdout/stderr 모두 수집하고 레벨은 severity로 정해집니다.
    handler = logging.StreamHandler()
    is_json = log_format == "json"
    handler.setFormatter(JsonFormatter() if is_json else logging.Formatter(TEXT_FORMAT))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)

    if is_json:
        # uvicorn은 자기 핸들러로 텍스트를 찍으므로 root로 넘겨 기동/종료·ASGI 예외 로그도 JSON으로 만듭니다.
        # (uvicorn.error는 uvicorn으로 전파됨. access 로그는 Cloud Run 요청 로그와 중복이라 Dockerfile에서 끔)
        uvicorn_logger = logging.getLogger("uvicorn")
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
