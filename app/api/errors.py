from fastapi import Request
from fastapi.responses import JSONResponse
from .schemas import ErrorResponse

class APIException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code

class ImageNotFoundError(APIException):
    def __init__(self, message: str = "Image not found"):
        super().__init__(code="IMAGE_NOT_FOUND", message=message, status_code=404)

class FileTooLargeError(APIException):
    def __init__(self, message: str = "File too large. Max 10MB allowed."):
        super().__init__(code="PAYLOAD_TOO_LARGE", message=message, status_code=413)

async def api_exception_handler(request: Request, exc: APIException):
    request_id = getattr(request.state, "request_id", None)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.message, "code": exc.code, "request_id": request_id}
    )

async def global_exception_handler(request: Request, exc: Exception):
    import logging
    logger = logging.getLogger("app.errors")
    request_id = getattr(request.state, "request_id", None)
    logger.error(f"Unhandled Exception [req_id={request_id}]: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal Server Error", "code": "INTERNAL_ERROR", "request_id": request_id}
    )
