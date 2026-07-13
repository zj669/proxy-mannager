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
from .vless import ParsedNode, hash_subscription_token


def node_to_payload(node: ProxyNode, include_source: bool = False) -> dict:
    config = node.config or {}
    public_extra_params = config.get("extra_params", {})
    payload = {
        "id": node.id,
        "name": node.name,
        "kind": "proxy",
        "chain_id": None,
        "hop_count": None,
        "node_type": node.node_type,
        "protocol": node.node_type,
        "config": config,
        "server": config.get("server"),
        "port": config.get("port"),
        "uuid": config.get("uuid") if node.node_type == "vless" else None,
        "encryption": config.get("encryption"),
        "security": config.get("security"),
        "flow": config.get("flow"),
        "network": config.get("network"),
        "sni": config.get("sni"),
        "public_key": config.get("public_key"),
        "short_id": config.get("short_id"),
        "client_fingerprint": config.get("client_fingerprint"),
        "extra_params": public_extra_params,
        "source_uri": node.source_uri if include_source and node.node_type == "vless" else None,
        "enabled": node.enabled,
        "created_at": node.created_at,
        "updated_at": node.updated_at,
    }
    return payload


def orchestration_to_node_payload(orchestration: Orchestration) -> dict:
    links = sorted(orchestration.node_links, key=lambda link: link.position)
    return {
        "id": orchestration.id,
        "name": orchestration.name,
        "kind": "chain",
        "chain_id": orchestration.id,
        "hop_count": len(links),
        "node_type": "chain",
        "protocol": "mihomo-chain",
        "config": {"orchestration_id": orchestration.id, "hop_count": len(links)},
        "server": None,
        "port": None,
        "uuid": None,
        "encryption": None,
        "security": None,
        "flow": None,
        "network": None,
        "sni": None,
        "public_key": None,
        "short_id": None,
        "client_fingerprint": None,
        "extra_params": {},
        "source_uri": None,
        "enabled": bool(links) and all(link.node.enabled for link in links),
        "created_at": orchestration.created_at,
        "updated_at": orchestration.updated_at,
    }


def list_catalog_nodes(db: Session) -> list[dict]:
    proxy_nodes = db.scalars(select(ProxyNode)).all()
    orchestrations = db.scalars(select(Orchestration)).all()
    entries = [node_to_payload(node) for node in proxy_nodes]
    entries.extend(orchestration_to_node_payload(orchestration) for orchestration in orchestrations)
    return sorted(entries, key=lambda entry: entry["created_at"], reverse=True)


def get_catalog_node(db: Session, node_id: str, include_source: bool = False) -> dict:
    node = db.get(ProxyNode, node_id)
    if node:
        return node_to_payload(node, include_source=include_source)
    orchestration = db.get(Orchestration, node_id)
    if orchestration:
        return orchestration_to_node_payload(orchestration)
    raise DomainError("node_not_found", "节点不存在", status_code=404, field="id")


def orchestration_url(settings: Settings, token: str) -> str:
    path = f"/subscriptions/{quote(token, safe='')}.yaml"
    return f"{settings.public_base_url.rstrip('/')}{path}" if settings.public_base_url else path


def create_subscription_token() -> str:
    return secrets.token_urlsafe(32)


def create_node(db: Session, parsed: ParsedNode) -> tuple[ProxyNode, bool]:
    existing = db.scalar(select(ProxyNode).where(ProxyNode.source_hash == parsed.source_hash))
    if existing:
        return existing, False
    node = ProxyNode(
        name=parsed.name,
        node_type=parsed.node_type,
        config=parsed.config,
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
    proxy_rows = db.scalars(select(ProxyNode).where(ProxyNode.id.in_(node_ids))).all()
    orchestration_rows = db.scalars(select(Orchestration).where(Orchestration.id.in_(node_ids))).all()
    proxy_by_id = {node.id: node for node in proxy_rows}
    orchestration_by_id = {orchestration.id: orchestration for orchestration in orchestration_rows}
    expanded_nodes: list[ProxyNode] = []
    for node_id in node_ids:
        proxy_node = proxy_by_id.get(node_id)
        orchestration = orchestration_by_id.get(node_id)
        if proxy_node and orchestration:
            raise DomainError("ambiguous_node", f"节点标识重复: {node_id}", status_code=409, field="node_ids")
        if proxy_node:
            expanded_nodes.append(proxy_node)
            continue
        if orchestration:
            links = sorted(orchestration.node_links, key=lambda link: link.position)
            expanded_nodes.extend(link.node for link in links)
            continue
        raise DomainError("unknown_node", f"节点不存在: {node_id}", status_code=404, field="node_ids")
    if len({node.id for node in expanded_nodes}) != len(expanded_nodes):
        raise DomainError("duplicate_node", "展开后的链路包含重复节点", status_code=422, field="node_ids")
    nodes = expanded_nodes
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
