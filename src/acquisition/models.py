"""SQLAlchemy models for acquired trade data and acquisition audit logs."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Index, Integer, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base."""


class TradeData(Base):
    """Normalized acquired UN Comtrade trade rows."""

    __tablename__ = "trade_data"

    reporter: Mapped[str] = mapped_column(String(100), primary_key=True)
    partner: Mapped[str] = mapped_column(String(100), primary_key=True)
    hs_code: Mapped[str] = mapped_column(String(4), primary_key=True)
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    trade_flow: Mapped[str] = mapped_column(String(10), primary_key=True)
    source: Mapped[str] = mapped_column(String(200), primary_key=True)
    product: Mapped[str | None] = mapped_column(String(500))
    trade_value: Mapped[float] = mapped_column(Numeric(20, 4))
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reporter_code: Mapped[str] = mapped_column(String(10))
    partner_code: Mapped[str] = mapped_column(String(100))


class AcquisitionLog(Base):
    """Audit log for every acquisition request."""

    __tablename__ = "acquisition_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    request_key: Mapped[str] = mapped_column(String(500))
    reporter_code: Mapped[str] = mapped_column(String(10))
    partner_code: Mapped[str] = mapped_column(String(100))
    hs_code: Mapped[str | None] = mapped_column(String(20))
    year: Mapped[int] = mapped_column(Integer)
    trade_flow: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(20))
    http_status: Mapped[int | None] = mapped_column(Integer)
    record_count: Mapped[int | None] = mapped_column(Integer)
    message: Mapped[str | None] = mapped_column(Text)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    __table_args__ = (Index("idx_acquisition_log_status", "status"),)
