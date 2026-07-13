import json
from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def migrate_proxy_nodes() -> None:
    """Add the generic node columns and migrate the pre-strategy schema."""
    with engine.begin() as connection:
        columns = {column["name"] for column in inspect(connection).get_columns("proxy_nodes")}
        if "node_type" not in columns:
            connection.exec_driver_sql("ALTER TABLE proxy_nodes ADD COLUMN node_type VARCHAR(40)")
        if "config" not in columns:
            connection.exec_driver_sql("ALTER TABLE proxy_nodes ADD COLUMN config JSON")

        legacy_columns = {
            "protocol",
            "server",
            "port",
            "uuid",
            "encryption",
            "security",
            "flow",
            "network",
            "sni",
            "public_key",
            "short_id",
            "client_fingerprint",
            "extra_params",
        }
        if not legacy_columns.issubset(columns):
            return

        rows = connection.execute(
            text(
                """
                SELECT id, protocol, server, port, uuid, encryption, security, flow,
                       network, sni, public_key, short_id, client_fingerprint, extra_params,
                       node_type, config
                FROM proxy_nodes
                """
            )
        ).mappings()
        for row in rows:
            current_config = row["config"] or {}
            if isinstance(current_config, str):
                current_config = json.loads(current_config)
            current_config = dict(current_config)
            node_type = row["protocol"] or "vless"
            stored_node_type = row["node_type"] or node_type
            if current_config and stored_node_type != "hysteria2":
                continue
            if stored_node_type == "hysteria2":
                legacy_params = current_config.get("extra_params") or row["extra_params"] or {}
                if isinstance(legacy_params, str):
                    legacy_params = json.loads(legacy_params)
                legacy_params = dict(legacy_params)
                known_legacy_keys = {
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
                if current_config and not (known_legacy_keys & legacy_params.keys()):
                    continue
                password = current_config.get("password") or legacy_params.pop("_credential", None) or row["uuid"]
                config = {
                    "server": current_config.get("server") or row["server"],
                    "port": current_config.get("port") or row["port"],
                    "password": password,
                }
                if legacy_params.get("sni") or row["sni"]:
                    config["sni"] = legacy_params.get("sni") or row["sni"]
                if legacy_params.get("alpn"):
                    config["alpn"] = [item.strip() for item in str(legacy_params["alpn"]).split(",") if item.strip()]
                if str(legacy_params.get("insecure", "")).lower() in {"1", "true", "yes", "on"} or str(legacy_params.get("allowInsecure", "")).lower() in {"1", "true", "yes", "on"}:
                    config["skip_cert_verify"] = True
                if legacy_params.get("pinSHA256"):
                    config["pin_sha256"] = legacy_params["pinSHA256"]
                for source_key, target_key in (("obfs", "obfs"), ("obfs-password", "obfs_password"), ("fastopen", "fast_open"), ("upmbps", "up"), ("downmbps", "down"), ("mport", "ports"), ("hop-interval", "hop_interval")):
                    if legacy_params.get(source_key):
                        config[target_key] = legacy_params[source_key]
                unknown_params = {
                    key: value for key, value in legacy_params.items() if key not in known_legacy_keys
                }
                if unknown_params:
                    config["extra_params"] = unknown_params
            else:
                extra_params = row["extra_params"] or {}
                if isinstance(extra_params, str):
                    extra_params = json.loads(extra_params)
                extra_params = dict(extra_params)
                config = {
                    "server": row["server"],
                    "port": row["port"],
                    "uuid": row["uuid"],
                    "encryption": row["encryption"],
                    "security": row["security"],
                    "flow": row["flow"],
                    "network": row["network"],
                    "sni": row["sni"],
                    "public_key": row["public_key"],
                    "short_id": row["short_id"],
                    "client_fingerprint": row["client_fingerprint"],
                }
                if extra_params:
                    config["extra_params"] = extra_params
            connection.execute(
                text("UPDATE proxy_nodes SET node_type = :node_type, config = :config WHERE id = :id"),
                {"id": row["id"], "node_type": node_type, "config": json.dumps(config)},
            )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
