import json
import logging
import sys

from core.logging_config import JsonFormatter


def make_record(level=logging.WARNING, msg="캐시 조회 실패: %s", args=("key",), exc_info=None):
    return logging.LogRecord("clients.cache", level, __file__, 1, msg, args, exc_info)


def test_json_formatter_writes_severity_message_and_logger():
    line = JsonFormatter().format(make_record())

    assert json.loads(line) == {"severity": "WARNING", "message": "캐시 조회 실패: key", "logger": "clients.cache"}
    assert "캐시" in line  # 한글을 \uXXXX로 바꾸지 않음


def test_json_formatter_appends_traceback_to_message():
    try:
        raise ValueError("boom")
    except ValueError:
        record = make_record(level=logging.ERROR, exc_info=sys.exc_info())

    message = json.loads(JsonFormatter().format(record))["message"]

    assert message.startswith("캐시 조회 실패: key\nTraceback")
    assert "ValueError: boom" in message
