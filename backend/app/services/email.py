"""E-posta gönderimi. Geliştirmede konsola yazar; üretimde SMTP kullanır."""

import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from app.core.config import Settings, get_settings

logger = logging.getLogger("app.email")


class EmailSender(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


class ConsoleEmailSender:
    """YALNIZCA geliştirme içindir: e-postayı sunucu konsoluna yazdırır.

    Üretimde kullanılması config.py'deki denetimle engellenir.
    """

    def send(self, to: str, subject: str, body: str) -> None:
        logger.warning(
            "\n===== [GELİŞTİRME E-POSTASI – gönderilmedi] =====\n"
            "Alıcı : %s\nKonu  : %s\n\n%s\n=================================================",
            to,
            subject,
            body,
        )


class SmtpEmailSender:
    def __init__(self, settings: Settings):
        self.s = settings

    def send(self, to: str, subject: str, body: str) -> None:
        msg = EmailMessage()
        msg["From"] = self.s.email_from
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP(self.s.smtp_host, self.s.smtp_port, timeout=15) as smtp:
            if self.s.smtp_starttls:
                smtp.starttls()
            if self.s.smtp_user:
                smtp.login(self.s.smtp_user, self.s.smtp_password)
            smtp.send_message(msg)


def get_email_sender() -> EmailSender:
    """FastAPI bağımlılığı. Testlerde sahte bir gönderici ile değiştirilir."""
    settings = get_settings()
    if settings.email_backend == "smtp":
        return SmtpEmailSender(settings)
    return ConsoleEmailSender()


def verification_email(code: str, minutes: int) -> tuple[str, str]:
    subject = "Yemek Dayanışma – E-posta doğrulama kodunuz"
    body = (
        "Merhaba,\n\n"
        f"Hesabınızı etkinleştirmek için doğrulama kodunuz: {code}\n\n"
        f"Kod {minutes} dakika geçerlidir ve yalnızca bir kez kullanılabilir.\n"
        "Bu işlemi siz yapmadıysanız bu e-postayı dikkate almayın; hesabınız oluşturulmaz.\n\n"
        "Dinamik Yemek İsrafı ve Askıda Öğün Ağı – Dokuz Eylül Üniversitesi"
    )
    return subject, body


def password_reset_email(code: str, minutes: int) -> tuple[str, str]:
    subject = "Yemek Dayanışma – Parola sıfırlama kodunuz"
    body = (
        "Merhaba,\n\n"
        f"Parolanızı sıfırlamak için doğrulama kodunuz: {code}\n\n"
        f"Kod {minutes} dakika geçerlidir ve yalnızca bir kez kullanılabilir.\n"
        "Bu isteği siz yapmadıysanız bu e-postayı dikkate almayın; parolanız değişmez.\n\n"
        "Dinamik Yemek İsrafı ve Askıda Öğün Ağı – Dokuz Eylül Üniversitesi"
    )
    return subject, body


def password_changed_email() -> tuple[str, str]:
    subject = "Yemek Dayanışma – Parolanız değiştirildi"
    body = (
        "Merhaba,\n\n"
        "Hesabınızın parolası az önce değiştirildi ve tüm açık oturumlarınız sonlandırıldı.\n"
        "Bu işlemi siz yapmadıysanız hemen yönetimle iletişime geçin.\n\n"
        "Dinamik Yemek İsrafı ve Askıda Öğün Ağı – Dokuz Eylül Üniversitesi"
    )
    return subject, body


def already_registered_email() -> tuple[str, str]:
    subject = "Yemek Dayanışma – Hesabınız zaten mevcut"
    body = (
        "Merhaba,\n\n"
        "Öğrenci numaranızla yeni bir kayıt isteği alındı; ancak bu numaraya ait etkin bir hesap "
        "zaten bulunuyor. Öğrenci numaranız ve parolanızla giriş yapabilirsiniz.\n\n"
        "Bu isteği siz yapmadıysanız herhangi bir işlem yapmanız gerekmez.\n\n"
        "Dinamik Yemek İsrafı ve Askıda Öğün Ağı – Dokuz Eylül Üniversitesi"
    )
    return subject, body
