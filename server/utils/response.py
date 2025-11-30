from typing import Optional


def success_response(message: Optional[str] = None, data: Optional[dict] = None) -> dict:
    response = {"status": "success"}
    if message:
        response["message"] = message
    if data is not None:
        response["data"] = data
    return response


def error_response(message: str, data: Optional[dict] = None) -> dict:
    response = {"status": "error", "message": message}
    if data is not None:
        response["data"] = data
    return response


def warning_response(message: str, data: Optional[dict] = None) -> dict:
    response = {"status": "warning", "message": message}
    if data is not None:
        response["data"] = data
    return response