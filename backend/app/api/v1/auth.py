from typing import Annotated

from fastapi import APIRouter, Cookie, Request, Response, status

from app.core.config import get_settings
from app.deps import CurrentUser, DbSession, Mailer, client_ip, rate_limit
from app.models import User
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    VerifyEmailRequest,
)
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE_PATH = "/api/v1/auth"

REGISTER_MESSAGE = (
    "Öğrenci numaranız üniversite listesinde kayıtlıysa, üniversite e-posta adresinize bir "
    "doğrulama kodu gönderildi. E-posta birkaç dakika içinde gelmezse numaranızı kontrol edip "
    "tekrar deneyin veya yönetimle iletişime geçin."
)


def user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        role=user.role,
        display_name=user.display_name,
        email=user.contact_email,
        student_no=user.student_record.student_no if user.student_record else None,
    )


def _set_refresh_cookie(response: Response, token: str) -> None:
    s = get_settings()
    response.set_cookie(
        key=s.refresh_cookie_name,
        value=token,
        max_age=s.refresh_token_days * 24 * 3600,
        httponly=True,  # JavaScript okuyamaz (XSS'e karşı)
        secure=s.cookie_secure,
        samesite="strict",  # başka sitelerden gönderilmez (CSRF'e karşı)
        path=REFRESH_COOKIE_PATH,
    )


def _token_response(response: Response, tokens: auth_service.IssuedTokens) -> TokenResponse:
    _set_refresh_cookie(response, tokens.refresh_token)
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(
        access_token=tokens.access_token,
        expires_in=tokens.expires_in,
        user=user_out(tokens.user),
    )


RefreshCookie = Annotated[str | None, Cookie(alias=get_settings().refresh_cookie_name)]


@router.post(
    "/register",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=MessageResponse,
    dependencies=[rate_limit("auth_register")],
)
def register(body: RegisterRequest, request: Request, db: DbSession, mailer: Mailer):
    """1. adım: Öğrenci numarası listede ise üniversite e-postasına kod gönderilir.

    Yanıt, numaranın listede olup olmamasından bağımsız olarak HER ZAMAN aynıdır.
    """
    auth_service.request_registration(db, mailer, body.student_no, client_ip(request))
    return MessageResponse(message=REGISTER_MESSAGE)


@router.post(
    "/verify-email",
    status_code=status.HTTP_201_CREATED,
    response_model=MessageResponse,
    dependencies=[rate_limit("auth_verify")],
)
def verify_email(body: VerifyEmailRequest, request: Request, db: DbSession):
    """2. adım: Kod doğrulanır, parola belirlenir ve hesap etkinleştirilir."""
    auth_service.complete_registration(
        db, body.student_no, body.code, body.password, client_ip(request)
    )
    return MessageResponse(message="Hesabınız etkinleştirildi. Giriş yapabilirsiniz.")


RESET_MESSAGE = (
    "Bu bilgilere ait etkin bir hesap varsa, kayıtlı e-posta adresinize bir parola sıfırlama kodu "
    "gönderildi. Öğrenciler için bu adres üniversite e-postanızdır."
)


@router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=MessageResponse,
    dependencies=[rate_limit("auth_reset_request")],
)
def password_reset_request(
    body: PasswordResetRequest, request: Request, db: DbSession, mailer: Mailer
):
    """Parola sıfırlama kodu ister. Yanıt, hesabın var olup olmamasından bağımsız olarak AYNIDIR."""
    auth_service.request_password_reset(db, mailer, body.username, client_ip(request))
    return MessageResponse(message=RESET_MESSAGE)


@router.post(
    "/password-reset/confirm",
    response_model=MessageResponse,
    dependencies=[rate_limit("auth_verify")],
)
def password_reset_confirm(
    body: PasswordResetConfirm, request: Request, db: DbSession, mailer: Mailer
):
    """Kodu doğrular ve yeni parolayı belirler. Tüm açık oturumlar sonlandırılır."""
    auth_service.complete_password_reset(
        db, mailer, body.username, body.code, body.new_password, client_ip(request)
    )
    return MessageResponse(
        message="Parolanız değiştirildi. Tüm oturumlarınız kapatıldı; yeni parolanızla giriş yapın."
    )


@router.post("/login", response_model=TokenResponse, dependencies=[rate_limit("auth_login")])
def login(body: LoginRequest, request: Request, response: Response, db: DbSession):
    """Öğrenci numarası veya e-posta + parola ile giriş. Access token döner; refresh token httpOnly
    cookie'ye yazılır.
    """
    tokens = auth_service.login(db, body.username, body.password, client_ip(request))
    return _token_response(response, tokens)


@router.post("/refresh", response_model=TokenResponse, dependencies=[rate_limit("auth_refresh")])
def refresh(request: Request, response: Response, db: DbSession, token: RefreshCookie = None):
    """httpOnly cookie'deki refresh token ile yeni access token alınır (token döndürülür)."""
    tokens = auth_service.refresh_session(db, token, client_ip(request))
    return _token_response(response, tokens)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, db: DbSession, token: RefreshCookie = None):
    """Oturumu kapatır: refresh token iptal edilir ve cookie silinir."""
    auth_service.logout(db, token)
    response.delete_cookie(
        get_settings().refresh_cookie_name,
        path=REFRESH_COOKIE_PATH,
        secure=get_settings().cookie_secure,
        httponly=True,
        samesite="strict",
    )


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    """Giriş yapmış kullanıcının bilgileri (rol, görünen ad, e-posta, öğrenci numarası)."""
    return user_out(user)
