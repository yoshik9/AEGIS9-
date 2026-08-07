"""
SQLAlchemy Declarative Base
----------------------------
All ORM models inherit from `Base`.  Import this in every model file so
Alembic's autogenerate can discover the schema automatically.
"""

from sqlalchemy.orm import DeclarativeBase, MappedColumn
from sqlalchemy import DateTime, func
import uuid
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import mapped_column


class Base(DeclarativeBase):
    """Project-wide declarative base."""
    pass
