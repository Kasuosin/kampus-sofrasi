"""Ortak FastAPI bağımlılıkları.

S1'de buraya aktif kullanıcı (CurrentUser) ve rol kontrolü (require_role) eklenecek.
"""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db

DbSession = Annotated[Session, Depends(get_db)]
