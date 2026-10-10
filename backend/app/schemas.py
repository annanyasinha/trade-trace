from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TradeEventRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    event_id: UUID = Field(alias="eventId")
    trade_id: str = Field(alias="tradeId", min_length=1, max_length=100)
    version: str
    source_system: str = Field(alias="sourceSystem", min_length=1)
    event_status: str = Field(alias="eventStatus", min_length=1)
    timestamp: datetime
    payload: str
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("version", mode="before")
    @classmethod
    def normalize_version(cls, value: object) -> str:
        text = str(value).strip()
        if not text.isdigit() or len(text) > 3:
            raise ValueError("version must contain one to three digits")
        return text.zfill(3)

    @field_validator("source_system")
    @classmethod
    def normalize_source_system(cls, value: str) -> str:
        return value.strip().upper()


class IngestionResponse(BaseModel):
    event_id: UUID | None = Field(alias="eventId", default=None)
    result: str
    code: str | None = None
    message: str | None = None
