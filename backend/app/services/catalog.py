from __future__ import annotations

import secrets
from collections.abc import Sequence
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.config import Settings
from ..core.errors import DomainError
from ..models import Orchestration, OrchestrationNode, ProxyNode
from .mihomo import compile_orchestration
from .vless import ParsedVless, hash_subscription_token, parse_vless_uri


def node_to_payload(node: ProxyNode, include_source: bool = False) -> dict:
    payload = {
        "id": node.id,
        "name": node.name,
        "protocol": node.protocol,
        "server": node.server,
        "port": node.port,
        "uuid": node.uuid,
        "encryption": node.encryption,
        "security": node.security,
        "flow": node.flow,
        "network": node.network,
        "sni": node.sni,
        "public_key": node.public_key,
        "short_id": node.short_id,
        "client_fingerprint": node.client_fingerprint,
        "extra_params": node.extra_params or {},
        "source_uri": node.source_uri if include_source else None,
        "enabled": node.enabled,
        "created_at": node.created_at,
        "updated_at": node.updated_at,
    }
    return payload


def orchestration_url(settings: Settings, token: str) -> str:
    path = f"/subscriptions/{quote(token, safe='')}.yaml"
    return f"{settings.public_base_url.rstrip('/')}{path}" if settings.public_base_url else path


def create_subscription_token() -> str:
    return secrets.token_urlsafe(32)


def create_node(db: Session, parsed: ParsedVless) -> tuple[ProxyNode, bool]:
    existing = db.scalar(select(ProxyNode).where(ProxyNode.source_hash == parsed.source_hash))
    if existing:
        return existing, False
    node = ProxyNode(
        name=parsed.name,
        protocol="vless",
        server=parsed.server,
        port=parsed.port,
        uuid=parsed.uuid,
        encryption=parsed.encryption,
        security=parsed.security,
        flow=parsed.flow,
        network=parsed.network,
        sni=parsed.sni,
        public_key=parsed.public_key,
        short_id=parsed.short_id,
        client_fingerprint=parsed.client_fingerprint,
        extra_params=parsed.extra_params,
        source_uri=parsed.source_uri,
        source_hash=parsed.source_hash,
    )
    db.add(node)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(ProxyNode).where(ProxyNode.source_hash == parsed.source_hash))
        if existing:
            return existing, False
        raise
    db.refresh(node)
    return node, True


def resolve_nodes(db: Session, node_ids: Sequence[str], allow_disabled: bool = True) -> list[ProxyNode]:
    if not node_ids:
        raise DomainError("empty_orchestration", "编排至少需要一个节点", status_code=422, field="node_ids")
    if len(set(node_ids)) != len(node_ids):
        raise DomainError("duplicate_node", "同一个节点不能在一条链路中重复出现", status_code=422, field="node_ids")
    rows = db.scalars(select(ProxyNode).where(ProxyNode.id.in_(node_ids))).all()
    by_id = {node.id: node for node in rows}
    missing = next((node_id for node_id in node_ids if node_id not in by_id), None)
    if missing:
        raise DomainError("unknown_node", f"节点不存在: {missing}", status_code=404, field="node_ids")
    nodes = [by_id[node_id] for node_id in node_ids]
    if not allow_disabled and any(not node.enabled for node in nodes):
        raise DomainError("disabled_node", "编排包含已禁用节点", status_code=422, field="node_ids")
    return nodes


def attach_nodes(orchestration: Orchestration, nodes: list[ProxyNode]) -> None:
    orchestration.node_links = [
        OrchestrationNode(node=node, position=position) for position, node in enumerate(nodes)
    ]


def get_orchestration(db: Session, orchestration_id: str) -> Orchestration:
    orchestration = db.get(Orchestration, orchestration_id)
    if not orchestration:
        raise DomainError("orchestration_not_found", "编排不存在", status_code=404, field="id")
    return orchestration


def create_orchestration(
    db: Session, settings: Settings, name: str, description: str | None, node_ids: list[str]
) -> tuple[Orchestration, str]:
    nodes = resolve_nodes(db, node_ids)
    token = create_subscription_token()
    orchestration = Orchestration(
        name=name.strip(),
        description=description,
        subscription_token_hash=hash_subscription_token(token),
        token_hint=f"...{token[-6:]}",
    )
    attach_nodes(orchestration, nodes)
    db.add(orchestration)
    db.commit()
    db.refresh(orchestration)
    return orchestration, token


def update_orchestration(
    db: Session, orchestration_id: str, name: str, description: str | None, node_ids: list[str]
) -> Orchestration:
    orchestration = get_orchestration(db, orchestration_id)
    nodes = resolve_nodes(db, node_ids)
    orchestration.name = name.strip()
    orchestration.description = description
    orchestration.node_links.clear()
    db.flush()
    attach_nodes(orchestration, nodes)
    db.commit()
    db.refresh(orchestration)
    return orchestration


def get_orchestration_by_token(db: Session, token: str) -> Orchestration:
    orchestration = db.scalar(
        select(Orchestration).where(Orchestration.subscription_token_hash == hash_subscription_token(token))
    )
    if not orchestration:
        raise DomainError("invalid_subscription_token", "订阅链接无效或已失效", status_code=404)
    return orchestration


def render_subscription(orchestration: Orchestration, settings: Settings) -> tuple[str, list[str]]:
    rendered, aliases = compile_orchestration(orchestration)
    return rendered, aliases


def rotate_token(db: Session, settings: Settings, orchestration_id: str) -> tuple[Orchestration, str]:
    orchestration = get_orchestration(db, orchestration_id)
    token = create_subscription_token()
    orchestration.subscription_token_hash = hash_subscription_token(token)
    orchestration.token_hint = f"...{token[-6:]}"
    db.commit()
    db.refresh(orchestration)
    return orchestration, token
