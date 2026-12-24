"""로그 출력 형식.

LOG_FORMAT=json이면 한 줄 JSON + severity 필드로 출력합니다. Cloud Run은 stdout의 JSON 한 줄을
구조화 로그로 읽어 severity를 로그 레벨로 씁니다 — 텍스트 로그는 레벨이 모두 DEFAULT로 잡혀
`model output malformed`, `glossary extraction failed` warning만 걸러 볼 수 없습니다.
로컬 개발은 기본값 text로 읽기 쉽게 둡니다.
"""

import json
import logging
from datetime import datetime, timezone

TEXT_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"

# uvicorn은 앱을 import하기 전에 이 로거들에 자기 핸들러를 붙입니다.
# json 모드에서는 핸들러를 떼고 루트로 올려 같은 형식으로 나가게 합니다.
UVICORN_LOGGERS = ("uvicorn", "uvicorn.error", "uvicorn.access")


class JsonFormatter(logging.Formatter):
    """Cloud Logging이 읽는 필드(severity, message, time)로 한 줄 JSON을 만듭니다."""

    def format(self, record: logging.LogRecord) -> str:
        message = record.getMessage()
        if record.exc_info:
            # Cloud Error Reporting은 message 안의 스택 트레이스로 에러를 묶습니다.
            message = f"{message}\n{self.formatException(record.exc_info)}"
        entry = {
            "severity": record.levelname,
            "message": message,
            "logger": record.name,
            "time": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
        }
        return json.dumps(entry, ensure_ascii=False)


def configure_logging(log_format: str) -> None:
    handler = logging.StreamHandler()
    if log_format == "json":
        handler.setFormatter(JsonFormatter())
        for name in UVICORN_LOGGERS:
            uvicorn_logger = logging.getLogger(name)
            # 핸들러가 없는 로거는 건드리지 않습니다 — --no-access-log는 uvicorn.access의 핸들러를 떼고
            # propagate=False로 끄는데, 루트로 올리면 끈 액세스 로그가 다시 나옵니다.
            if uvicorn_logger.handlers:
                uvicorn_logger.handlers = []
                uvicorn_logger.propagate = True
    else:
        handler.setFormatter(logging.Formatter(TEXT_FORMAT))

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)
