"""IP bazlı hız sınırı (kayan pencere, süreç içi bellek).

SINIRLILIK: Sayaçlar süreç belleğindedir. Birden fazla sunucu süreci/sunucu çalıştırılırsa her süreç
kendi sayacını tutar; üretimde ters vekil sunucuda (ör. Nginx `limit_req`) da sınır uygulanmalıdır
(dok. §10.3). Ek altyapı (Redis vb.) bilinçli olarak eklenmedi.
"""

import threading
import time
from collections import defaultdict, deque


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._blocked: dict[tuple[str, str], float] = {}  # engelleme döneminin bitişi
        self._lock = threading.Lock()

    def hit(self, bucket: str, key: str, limit: int, window: float) -> tuple[int | None, bool]:
        """İsteği sayar. (retry_after_saniye | None, yeni_engelleme_mi) döner.

        yeni_engelleme_mi: bu anahtar için yeni bir engelleme dönemi başladıysa True (işlem kaydı
        yalnızca o an yazılır; kayıtlar şişmez).
        """
        now = time.monotonic()
        k = (bucket, key)
        with self._lock:
            q = self._hits[k]
            while q and q[0] <= now - window:
                q.popleft()
            if len(q) >= limit:
                retry = max(1, int(q[0] + window - now) + 1)
                new_block = self._blocked.get(k, 0) <= now
                self._blocked[k] = now + retry
                return retry, new_block
            q.append(now)
            if len(self._hits) > 50_000:  # bellek koruması: boş kalan anahtarları temizle
                for key_ in [x for x, v in self._hits.items() if not v]:
                    del self._hits[key_]
            return None, False

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
            self._blocked.clear()


limiter = SlidingWindowLimiter()

# (istek sayısı, pencere saniye) – IP başına
LIMITS: dict[str, tuple[int, int]] = {
    "auth_login": (20, 300),
    "auth_register": (10, 900),  # kayıt isteği ve kodu yeniden gönderme
    "auth_verify": (20, 900),  # e-posta doğrulama ve parola sıfırlama onayı
    "auth_reset_request": (10, 900),
    "reservation_create": (30, 60),
    "support_claim": (20, 60),
    "delivery_verify": (120, 60),  # görevli cihazı yoğun serviste hızlı okutabilir
    # S6: her sayfa açılışı 1 refresh yapar ve kampüs NAT'ı IP paylaştırır; yalnızca yük amaçlı
    # kötüye kullanıma karşı cömert sınır (token zaten tahmin edilemez)
    "auth_refresh": (600, 60),
    "admin_reports": (30, 60),  # S6: ağır rapor sorguları
}
