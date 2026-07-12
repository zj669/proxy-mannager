from __future__ import annotations

import re
from typing import Any

import yaml

from ..core.errors import DomainError
from ..models import Orchestration, ProxyNode


def _safe_alias(value: str) -> str:
    ascii_value = value.encode("ascii", "ignore").decode("ascii")
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_value).strip("-").lower()
    return normalized or "chain"


def compile_orchestration(orchestration: Orchestration) -> tuple[str, list[str]]:
    links = sorted(orchestration.node_links, key=lambda link: link.position)
    if not links:
        raise DomainError("empty_orchestration", "编排至少需要一个节点", status_code=422, field="node_ids")
    if any(not link.node.enabled for link in links):
        raise DomainError("disabled_node", "编排包含已禁用节点", status_code=422, field="node_ids")

    chain_prefix = f"chain-{orchestration.id[:8]}-{_safe_alias(orchestration.name)}"
    aliases: list[str] = []
    proxy_definitions: list[dict[str, Any]] = []
    for index, link in enumerate(links):
        node = link.node
        role = "entry" if index == 0 else "exit" if index == len(links) - 1 else "relay"
        alias = f"{chain_prefix}-{index + 1:02d}-{role}"
        aliases.append(alias)
        proxy_definitions.append(
            node_to_mihomo_proxy(node, alias, aliases[index - 1] if index else None)
        )

    group_name = f"{_safe_alias(orchestration.name)}-{orchestration.id[:8]}"
    document: dict[str, Any] = {
        "mixed-port": 7890,
        "allow-lan": False,
        "mode": "rule",
        "log-level": "info",
        "proxies": proxy_definitions,
        "proxy-groups": [{"name": group_name, "type": "select", "proxies": [aliases[-1]]}],
        "rules": [f"MATCH,{group_name}"],
    }
    rendered = yaml.safe_dump(document, allow_unicode=True, sort_keys=False, default_flow_style=False)
    return rendered, aliases


def node_to_mihomo_proxy(node: ProxyNode, alias: str, dialer_proxy: str | None) -> dict[str, Any]:
    proxy: dict[str, Any] = {
        "name": alias,
        "type": "vless",
        "server": node.server,
        "port": node.port,
        "uuid": node.uuid,
        "udp": True,
        "network": node.network or "tcp",
        "encryption": "" if node.encryption in (None, "", "none") else node.encryption,
    }
    if node.flow:
        proxy["flow"] = node.flow
        proxy["packet-encoding"] = "xudp"
    if node.security in {"tls", "reality"}:
        proxy["tls"] = True
    if node.sni:
        proxy["servername"] = node.sni
    if node.client_fingerprint:
        proxy["client-fingerprint"] = node.client_fingerprint
    if node.security == "reality":
        proxy["skip-cert-verify"] = True
        reality_opts: dict[str, str] = {"public-key": node.public_key or ""}
        if node.short_id:
            reality_opts["short-id"] = node.short_id
        proxy["reality-opts"] = reality_opts
    if dialer_proxy:
        proxy["dialer-proxy"] = dialer_proxy
    return proxy
