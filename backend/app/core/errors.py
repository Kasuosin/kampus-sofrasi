"""Uygulama hataları ve tutarlı hata yanıtı biçimi: {"detail": "...", "code": "..."}."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

_HTTP_MESSAGES = {
    404: ("not_found", "İstenen adres bulunamadı."),
    405: ("method_not_allowed", "Bu işlem bu adreste desteklenmiyor."),
}


class AppError(Exception):
    """Servis katmanının fırlattığı, kullanıcıya gösterilebilir hata."""

    def __init__(
        self,
        status_code: int,
        code: str,
        detail: str,
        headers: dict[str, str] | None = None,
    ):
        super().__init__(detail)
        self.status_code = status_code
        self.code = code
        self.detail = detail
        self.headers = headers


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "code": exc.code},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Girilen değer (ör. parola) yanıta geri yansıtılmaz; yalnızca alan ve neden döner
        fields = [
            {"field": ".".join(str(p) for p in err["loc"] if p != "body"), "error": err["msg"]}
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Gönderilen bilgiler geçersiz.",
                "code": "validation_error",
                "fields": fields,
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        # Çerçevenin ürettiği hatalar (bilinmeyen adres vb.) da aynı biçimde ve Türkçe döner
        code, detail = _HTTP_MESSAGES.get(exc.status_code, ("http_error", "İstek işlenemedi."))
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail, "code": code},
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(Exception)
    async def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        # Ayrıntı yalnızca sunucu loguna yazılır; istemciye iç bilgi (SQL, yol, yığın) gönderilmez
        logger.exception("Beklenmeyen hata: %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Beklenmeyen bir hata oluştu. Lütfen daha sonra tekrar deneyin.",
                "code": "internal_error",
            },
        )
