import uuid

from pydantic import BaseModel, Field

from app.models import UserRole

StudentNo = Field(min_length=5, max_length=15, pattern=r"^\s*\d{5,15}\s*$", examples=["9990000001"])


class RegisterRequest(BaseModel):
    student_no: str = StudentNo


class VerifyEmailRequest(BaseModel):
    student_no: str = StudentNo
    code: str = Field(pattern=r"^\d{6}$", examples=["123456"])
    # Uzunluk sınırı: en az 10 (NIST SP 800-63B önerisiyle uyumlu), en fazla 128 (argon2 DoS önlemi)
    password: str = Field(min_length=10, max_length=128)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=254, description="Öğrenci no veya e-posta")
    password: str = Field(min_length=1, max_length=128)


class PasswordResetRequest(BaseModel):
    username: str = Field(min_length=1, max_length=254, description="Öğrenci no veya e-posta")


class PasswordResetConfirm(BaseModel):
    username: str = Field(min_length=1, max_length=254)
    code: str = Field(pattern=r"^\d{6}$")
    new_password: str = Field(min_length=10, max_length=128)


class MessageResponse(BaseModel):
    message: str


class UserOut(BaseModel):
    id: uuid.UUID
    role: UserRole
    display_name: str
    email: str
    # Yalnızca kullanıcının kendisine döner; başka kullanıcılara gösterilmez
    student_no: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth2 token türü, gizli bilgi değil
    expires_in: int
    user: UserOut
