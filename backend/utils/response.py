from typing import Any
from datetime import datetime, timezone
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder


def api_response(
    data: Any = None,
    message: str = "Success",
    status_code: int = 200,
    success: bool = True
) -> JSONResponse:
    """Standardized API response wrapper returning { success, message, data, timestamp }."""
    if hasattr(data, "model_dump"):
        encoded_data = data.model_dump()
    else:
        encoded_data = jsonable_encoder(data)

    payload = {
        "success": success,
        "message": message,
        "data": encoded_data,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    return JSONResponse(status_code=status_code, content=payload)
