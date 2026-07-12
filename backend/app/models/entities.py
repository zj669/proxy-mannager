from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.db import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProxyNode(Base):
    __tablename__ = "proxy_nodes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    protocol: Mapped[str] = mapped_column(String(20), nullable=False, default="vless")
    server: Mapped[str] = mapped_column(String(255), nullable=False)
    port: Mapped[int] = mapped_column(Integer, nullable=False)
    uuid: Mapped[str] = mapped_column(String(36), nullable=False)
    encryption: Mapped[str | None] = mapped_column(String(40))
    security: Mapped[str | None] = mapped_column(String(40))
    flow: Mapped[str | None] = mapped_column(String(80))
    network: Mapped[str | None] = mapped_column(String(40))
    sni: Mapped[str | None] = mapped_column(String(255))
    public_key: Mapped[str | None] = mapped_column(String(255))
    short_id: Mapped[str | None] = mapped_column(String(255))
    client_fingerprint: Mapped[str | None] = mapped_column(String(80))
    extra_params: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    source_uri: Mapped[str] = mapped_column(Text, nullable=False)
    source_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    orchestration_links: Mapped[list["OrchestrationNode"]] = relationship(
        back_populates="node", cascade="all, delete-orphan"
    )


class Orchestration(Base):
    __tablename__ = "orchestrations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    subscription_token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    token_hint: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    node_links: Mapped[list["OrchestrationNode"]] = relationship(
        back_populates="orchestration", cascade="all, delete-orphan", order_by="OrchestrationNode.position"
    )


class OrchestrationNode(Base):
    __tablename__ = "orchestration_nodes"
    __table_args__ = (UniqueConstraint("orchestration_id", "position", name="uq_orchestration_position"),)

    orchestration_id: Mapped[str] = mapped_column(
        ForeignKey("orchestrations.id", ondelete="CASCADE"), primary_key=True
    )
    node_id: Mapped[str] = mapped_column(ForeignKey("proxy_nodes.id", ondelete="RESTRICT"), primary_key=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)

    orchestration: Mapped[Orchestration] = relationship(back_populates="node_links")
    node: Mapped[ProxyNode] = relationship(back_populates="orchestration_links")
