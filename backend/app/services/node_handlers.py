from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qs, quote, unquote, urlsplit
from uuid import UUID

from ..core.errors import DomainError


@dataclass(frozen=True)
class ParsedNode:
    name: str
    node_type: str
    config: dict[str, Any]
    source_uri: str
    source_hash: str

    @property
    def protocol(self) -> str:
        return self.node_type

    @property
    def server(self) -> str:
        return str(self.config["server"])

    @property
    def port(self) -> int:
        return int(self.config["port"])

    @property
    def uuid(self) -> str | None:
        return self.config.get("uuid") or self.config.get("password")

    @property
    def encryption(self) -> str | None:
        return self.config.get("encryption")

    @property
    def security(self) -> str | None:
        return self.config.get("security")

    @property
    def flow(self) -> str | None:
        return self.config.get("flow")

    @property
    def network(self) -> str | None:
        return self.config.get("network")

    @property
    def sni(self) -> str | None:
        return self.config.get("sni") or self.config.get("servername")

    @property
    def public_key(self) -> str | None:
        return self.config.get("public_key")

    @property
    def short_id(self) -> str | None:
        return self.config.get("short_id")

    @property
    def client_fingerprint(self) -> str | None:
        return self.config.get("client_fingerprint")

    @property
    def extra_params(self) -> dict[str, str]:
        return self.config.get("extra_params", {})


class NodeHandler(ABC):
    uri_scheme: str
    node_type: str

    @abstractmethod
    def parse(self, source_uri: str) -> ParsedNode:
        raise NotImplementedError

    @abstractmethod
    def to_mihomo(self, config: dict[str, Any], alias: str, dialer_proxy: str | None) -> dict[str, Any]:
        raise NotImplementedError


def _first(query: dict[str, list[str]], key: str) -> str | None:
    values = query.get(key)
    return values[0] if values else None


def _parse_endpoint(parsed, protocol_name: str) -> tuple[str, int]:
    if not parsed.hostname:
        raise DomainError("missing_server", f"{protocol_name} 链接缺少服务器地址", field="server")
    try:
        port = parsed.port
    except ValueError as exc:
        raise DomainError("invalid_port", "端口格式不正确", field="port") from exc
    if port is None or not 1 <= port <= 65535:
        raise DomainError("invalid_port", "端口必须在 1 到 65535 之间", field="port")
    return parsed.hostname, port


def _node_name(parsed, port: int) -> str:
    name = unquote(parsed.fragment).strip() or f"{parsed.hostname}:{port}"
    return name[:180]


def _query_hash(query: dict[str, list[str]]) -> str:
    pairs: list[tuple[str, str]] = []
    for key in sorted(query):
        for value in sorted(query[key]):
            pairs.append((key, value))
    return "&".join(f"{quote(key, safe='')}={quote(value, safe='')}" for key, value in pairs)


def _is_true(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


class VlessNodeHandler(NodeHandler):
    uri_scheme = "vless"
    node_type = "vless"
    supported_query_keys = {"encryption", "security", "flow", "type", "sni", "pbk", "sid", "fp"}

    def parse(self, source_uri: str) -> ParsedNode:
        raw = source_uri.strip()
        parsed = urlsplit(raw)
        if parsed.scheme.lower() != self.uri_scheme:
            raise DomainError("invalid_scheme", "只支持 vless:// 节点链接", field="uri")
        if not parsed.username:
            raise DomainError("missing_uuid", "VLESS 链接缺少 UUID", field="uri")
        try:
            node_uuid = str(UUID(unquote(parsed.username)))
        except (ValueError, AttributeError) as exc:
            raise DomainError("invalid_uuid", "VLESS UUID 格式不正确", field="uuid") from exc
        server, port = _parse_endpoint(parsed, "VLESS")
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
            if key not in self.supported_query_keys and values
        }
        config = {
            "server": server,
            "port": port,
            "uuid": node_uuid,
            "encryption": _first(query, "encryption") or "none",
            "security": security,
            "flow": _first(query, "flow"),
            "network": network,
            "sni": _first(query, "sni"),
            "public_key": public_key,
            "short_id": _first(query, "sid"),
            "client_fingerprint": _first(query, "fp"),
            "extra_params": extra_params,
        }
        canonical = f"vless://{node_uuid}@{server}:{port}?{_query_hash(query)}"
        return ParsedNode(
            name=_node_name(parsed, port),
            node_type=self.node_type,
            config=config,
            source_uri=raw,
            source_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        )

    def to_mihomo(self, config: dict[str, Any], alias: str, dialer_proxy: str | None) -> dict[str, Any]:
        security = config.get("security")
        proxy: dict[str, Any] = {
            "name": alias,
            "type": "vless",
            "server": config["server"],
            "port": config["port"],
            "uuid": config["uuid"],
            "udp": True,
            "network": config.get("network") or "tcp",
            "encryption": "" if config.get("encryption") in (None, "", "none") else config["encryption"],
        }
        if config.get("flow"):
            proxy["flow"] = config["flow"]
            proxy["packet-encoding"] = "xudp"
        if security in {"tls", "reality"}:
            proxy["tls"] = True
        if config.get("sni"):
            proxy["servername"] = config["sni"]
        if config.get("client_fingerprint"):
            proxy["client-fingerprint"] = config["client_fingerprint"]
        if security == "reality":
            proxy["skip-cert-verify"] = True
            reality_opts: dict[str, str] = {"public-key": config.get("public_key") or ""}
            if config.get("short_id"):
                reality_opts["short-id"] = config["short_id"]
            proxy["reality-opts"] = reality_opts
        if dialer_proxy:
            proxy["dialer-proxy"] = dialer_proxy
        return proxy


class Hysteria2NodeHandler(NodeHandler):
    uri_scheme = "hysteria2"
    node_type = "hysteria2"
    supported_query_keys = {
        "alpn",
        "allowInsecure",
        "downmbps",
        "fastopen",
        "hop-interval",
        "insecure",
        "mport",
        "obfs",
        "obfs-password",
        "pinSHA256",
        "sni",
        "upmbps",
    }

    def parse(self, source_uri: str) -> ParsedNode:
        raw = source_uri.strip()
        parsed = urlsplit(raw)
        if parsed.scheme.lower() != self.uri_scheme:
            raise DomainError("invalid_scheme", "只支持 hysteria2:// 节点链接", field="uri")
        if "@" not in parsed.netloc:
            raise DomainError("missing_password", "Hysteria2 链接缺少密码", field="password")
        password = unquote(parsed.netloc.rsplit("@", 1)[0])
        if not password:
            raise DomainError("missing_password", "Hysteria2 链接缺少密码", field="password")
        server, port = _parse_endpoint(parsed, "Hysteria2")
        query = parse_qs(parsed.query, keep_blank_values=True)
        config: dict[str, Any] = {"server": server, "port": port, "password": password}
        if _first(query, "sni"):
            config["sni"] = _first(query, "sni")
        if _first(query, "alpn"):
            config["alpn"] = [item.strip() for item in _first(query, "alpn").split(",") if item.strip()]
        if _is_true(_first(query, "insecure")) or _is_true(_first(query, "allowInsecure")):
            config["skip_cert_verify"] = True
        if _first(query, "pinSHA256"):
            config["pin_sha256"] = _first(query, "pinSHA256")
        if _first(query, "obfs"):
            config["obfs"] = _first(query, "obfs")
        if _first(query, "obfs-password"):
            config["obfs_password"] = _first(query, "obfs-password")
        if _first(query, "fastopen"):
            config["fast_open"] = _is_true(_first(query, "fastopen"))
        for source_key, target_key in (("upmbps", "up"), ("downmbps", "down"), ("mport", "ports"), ("hop-interval", "hop_interval")):
            if _first(query, source_key):
                config[target_key] = _first(query, source_key)
        extra_params = {
            key: values[0]
            for key, values in query.items()
            if key not in self.supported_query_keys and values
        }
        if extra_params:
            config["extra_params"] = extra_params
        canonical = f"hysteria2://{quote(password, safe='')}@{server}:{port}?{_query_hash(query)}"
        return ParsedNode(
            name=_node_name(parsed, port),
            node_type=self.node_type,
            config=config,
            source_uri=raw,
            source_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        )

    def to_mihomo(self, config: dict[str, Any], alias: str, dialer_proxy: str | None) -> dict[str, Any]:
        proxy: dict[str, Any] = {
            "name": alias,
            "type": "hysteria2",
            "server": config["server"],
            "port": config["port"],
            "password": config["password"],
            "udp": True,
        }
        for source_key, target_key in (
            ("sni", "sni"),
            ("skip_cert_verify", "skip-cert-verify"),
            ("pin_sha256", "pin-sha256"),
            ("obfs", "obfs"),
            ("obfs_password", "obfs-password"),
            ("fast_open", "fast-open"),
            ("up", "up"),
            ("down", "down"),
            ("ports", "ports"),
            ("hop_interval", "hop-interval"),
        ):
            if config.get(source_key) is not None:
                proxy[target_key] = config[source_key]
        if config.get("alpn"):
            proxy["alpn"] = config["alpn"]
        if dialer_proxy:
            proxy["dialer-proxy"] = dialer_proxy
        return proxy


_HANDLERS_BY_SCHEME: dict[str, NodeHandler] = {
    handler.uri_scheme: handler for handler in (VlessNodeHandler(), Hysteria2NodeHandler())
}
_HANDLERS_BY_TYPE: dict[str, NodeHandler] = {handler.node_type: handler for handler in _HANDLERS_BY_SCHEME.values()}


def get_handler_for_uri(source_uri: str) -> NodeHandler:
    scheme = urlsplit(source_uri.strip()).scheme.lower()
    handler = _HANDLERS_BY_SCHEME.get(scheme)
    if not handler:
        raise DomainError("invalid_scheme", "只支持 vless:// 和 hysteria2:// 节点链接", field="uri")
    return handler


def get_handler(node_type: str) -> NodeHandler:
    handler = _HANDLERS_BY_TYPE.get(node_type)
    if not handler:
        raise DomainError("unsupported_protocol", f"暂不支持生成 {node_type} 节点", field="protocol")
    return handler


def parse_node_uri(source_uri: str) -> ParsedNode:
    return get_handler_for_uri(source_uri).parse(source_uri)


def parse_vless_uri(source_uri: str) -> ParsedNode:
    return _HANDLERS_BY_TYPE["vless"].parse(source_uri)


def parse_hysteria2_uri(source_uri: str) -> ParsedNode:
    return _HANDLERS_BY_TYPE["hysteria2"].parse(source_uri)
