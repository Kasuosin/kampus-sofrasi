"""APScheduler (BackgroundScheduler) yönetimi.

- start_scheduler() aynı süreçte kaç kez çağrılırsa çağrılsın tek bir zamanlayıcı ve tek bir iş
  (sabit id, replace_existing) oluşturur.
- max_instances=1: önceki tur bitmeden yeni tur başlamaz; coalesce=True: kaçırılan turlar tek
  turda birleştirilir.
- Süreçler arası mükerrerlik jobs/maintenance.py içindeki advisory lock ile önlenir.
"""

import logging
import threading

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import get_settings
from app.jobs.maintenance import run_maintenance

logger = logging.getLogger("app.scheduler")

JOB_ID = "maintenance"
_lock = threading.Lock()
_scheduler: BackgroundScheduler | None = None


def _safe_run() -> None:
    try:
        run_maintenance()
    except Exception:  # noqa: BLE001 - zamanlayıcı iş parçacığı çökmesin; hata loglanır
        logger.exception("Bakım işi başarısız oldu")


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    with _lock:
        if _scheduler is not None and _scheduler.running:
            return _scheduler
        scheduler = BackgroundScheduler(
            timezone="UTC",
            job_defaults={"coalesce": True, "max_instances": 1, "misfire_grace_time": 30},
        )
        scheduler.add_job(
            _safe_run,
            "interval",
            seconds=get_settings().scheduler_interval_seconds,
            id=JOB_ID,
            replace_existing=True,
        )
        scheduler.start()
        _scheduler = scheduler
        logger.info(
            "Zamanlayıcı başlatıldı (%ss aralık)", get_settings().scheduler_interval_seconds
        )
        return scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    with _lock:
        if _scheduler is not None and _scheduler.running:
            _scheduler.shutdown(wait=False)
        _scheduler = None
