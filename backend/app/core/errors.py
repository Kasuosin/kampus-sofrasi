"""Uygulama hataları ve tutarlı hata yanıtı biçimi: {"detail": "...", "code": "..."}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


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
