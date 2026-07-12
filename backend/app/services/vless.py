from __future__ import annotations

import hashlib
from dataclasses import dataclass
from urllib.parse import parse_qs, quote, unquote, urlsplit
from uuid import UUID

from ..core.errors import DomainError


@dataclass(frozen=True)
class ParsedVless:
    name: str
    server: str
    port: int
    uuid: str
    encryption: str
    security: str
    flow: str | None
    network: str
    sni: str | None
    public_key: str | None
    short_id: str | None
    client_fingerprint: str | None
    extra_params: dict[str, str]
    source_uri: str
    source_hash: str


SUPPORTED_QUERY_KEYS = {
    "encryption",
    "security",
    "flow",
    "type",
    "sni",
    "pbk",
    "sid",
    "fp",
}


def _first(query: dict[str, list[str]], key: str) -> str | None:
    values = query.get(key)
    return values[0] if values else None


def parse_vless_uri(source_uri: str) -> ParsedVless:
    raw = source_uri.strip()
    parsed = urlsplit(raw)
    if parsed.scheme.lower() != "vless":
        raise DomainError("invalid_scheme", "只支持 vless:// 节点链接", field="uri")
    if not parsed.username:
        raise DomainError("missing_uuid", "VLESS 链接缺少 UUID", field="uri")
    try:
        node_uuid = str(UUID(unquote(parsed.username)))
    except (ValueError, AttributeError) as exc:
        raise DomainError("invalid_uuid", "VLESS UUID 格式不正确", field="uuid") from exc
    if not parsed.hostname:
        raise DomainError("missing_server", "VLESS 链接缺少服务器地址", field="server")
    try:
        port = parsed.port
    except ValueError as exc:
        raise DomainError("invalid_port", "端口格式不正确", field="port") from exc
    if port is None or not 1 <= port <= 65535:
        raise DomainError("invalid_port", "端口必须在 1 到 65535 之间", field="port")

    query = parse_qs(parsed.query, keep_blank_values=True)
    security = (_first(query, "security") or "none").lower()
    network = (_first(query, "type") or "tcp").lower()
    if network != "tcp":
        raise DomainError("unsupported_network", "MVP 当前只支持 TCP VLESS 节点", field="type")
    public_key = _first(query, "pbk")
    if security == "reality" and not public_key:
        raise DomainError("missing_reality_public_key", "Reality 节点缺少 pbk 公钥", field="pbk")

    extra_params = {
        key: values[0]
        for key, values in query.items()
        if key not in SUPPORTED_QUERY_KEYS and values
    }
    name = unquote(parsed.fragment).strip() or f"{parsed.hostname}:{port}"
    if len(name) > 180:
        name = name[:180]
    server = parsed.hostname
    canonical_query = parse_query_for_hash(query)
    canonical = f"vless://{node_uuid}@{server}:{port}?{canonical_query}"
    source_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return ParsedVless(
        name=name,
        server=server,
        port=port,
        uuid=node_uuid,
        encryption=_first(query, "encryption") or "none",
        security=security,
        flow=_first(query, "flow"),
        network=network,
        sni=_first(query, "sni"),
        public_key=public_key,
        short_id=_first(query, "sid"),
        client_fingerprint=_first(query, "fp"),
        extra_params=extra_params,
        source_uri=raw,
        source_hash=source_hash,
    )


def parse_query_for_hash(query: dict[str, list[str]]) -> str:
    pairs: list[tuple[str, str]] = []
    for key in sorted(query):
        for value in sorted(query[key]):
            pairs.append((key, value))
    return "&".join(f"{quote(key, safe='')}={quote(value, safe='')}" for key, value in pairs)


def hash_subscription_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
