"""SQLAlchemy modelleri. Alembic'in görmesi için her yeni model burada içe aktarılmalıdır.

Modeller S1 sprintinde (docs/PROJECT_DOCUMENTATION.md §16) eklenecek.
"""

from app.models.base import Base

__all__ = ["Base"]
