from sqlalchemy import Float, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database import Base


class TradeEvent(Base):
    __tablename__ = "trade_events"

    event_id: Mapped[str] = mapped_column(String, primary_key=True)
    trade_id: Mapped[str] = mapped_column(String, index=True)
    version: Mapped[str] = mapped_column(String(3), index=True)
    source_system: Mapped[str] = mapped_column(String)
    event_status: Mapped[str] = mapped_column(String)
    occurred_at: Mapped[str] = mapped_column(String)
    received_at: Mapped[str] = mapped_column(String)
    payload: Mapped[str] = mapped_column(Text)
    anomaly_type: Mapped[str | None] = mapped_column(String, nullable=True)


class TradeState(Base):
    __tablename__ = "trade_states"

    trade_id: Mapped[str] = mapped_column(String, primary_key=True)
    version: Mapped[str] = mapped_column(String(3), primary_key=True)
    current_system: Mapped[str | None] = mapped_column(String, nullable=True)
    current_status: Mapped[str | None] = mapped_column(String, nullable=True)
    lifecycle_status: Mapped[str] = mapped_column(String)
    progress_percent: Mapped[float] = mapped_column(Float, default=0)
    expected_next_system: Mapped[str | None] = mapped_column(String, nullable=True)
    has_anomaly: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[str] = mapped_column(String)


class RejectedEvent(Base):
    __tablename__ = "rejected_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str | None] = mapped_column(String, nullable=True)
    trade_id: Mapped[str | None] = mapped_column(String, nullable=True)
    version: Mapped[str | None] = mapped_column(String, nullable=True)
    source_system: Mapped[str | None] = mapped_column(String, nullable=True)
    reason_code: Mapped[str] = mapped_column(String)
    reason_message: Mapped[str] = mapped_column(Text)
    raw_event: Mapped[str] = mapped_column(Text)
    received_at: Mapped[str] = mapped_column(String)


class SlaAlert(Base):
    __tablename__ = "sla_alerts"
    __table_args__ = (
        UniqueConstraint(
            "trade_id", "version", "from_system", "to_system", name="uq_sla_hop"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trade_id: Mapped[str] = mapped_column(String)
    version: Mapped[str] = mapped_column(String(3))
    from_system: Mapped[str] = mapped_column(String)
    to_system: Mapped[str] = mapped_column(String)
    sla_seconds: Mapped[int] = mapped_column(Integer)
    elapsed_seconds: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String, default="OPEN")
    created_at: Mapped[str] = mapped_column(String)
