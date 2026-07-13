from __future__ import annotations

import hashlib

from .node_handlers import (
    ParsedNode,
    parse_hysteria2_uri,
    parse_node_uri,
    parse_vless_uri,
)

ParsedVless = ParsedNode


def hash_subscription_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


__all__ = [
    "ParsedNode",
    "ParsedVless",
    "hash_subscription_token",
    "parse_hysteria2_uri",
    "parse_node_uri",
    "parse_vless_uri",
]
