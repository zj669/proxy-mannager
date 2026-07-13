from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class NodeImportRequest(BaseModel):
    uri: str = Field(min_length=1, max_length=4096)


class NodePatchRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=180)
    enabled: bool | None = None


class NodeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    kind: Literal["proxy", "chain"]
    chain_id: str | None = None
    hop_count: int | None = None
    node_type: str
    protocol: str
    config: dict[str, Any]
    server: str | None
    port: int | None
    uuid: str | None
    encryption: str | None
    security: str | None
    flow: str | None
    network: str | None
    sni: str | None
    public_key: str | None
    short_id: str | None
    client_fingerprint: str | None
    extra_params: dict[str, Any]
    source_uri: str | None = None
    enabled: bool
    created_at: datetime
    updated_at: datetime


class NodeImportResponse(BaseModel):
    node: NodeRead
    created: bool


class OrchestrationCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    node_ids: list[str] = Field(min_length=1, max_length=32)


class OrchestrationUpdateRequest(OrchestrationCreateRequest):
    pass


class OrchestrationRead(BaseModel):
    id: str
    name: str
    description: str | None
    token_hint: str
    subscription_url: str | None
    nodes: list[NodeRead]
    created_at: datetime
    updated_at: datetime


class OrchestrationCreateResponse(OrchestrationRead):
    subscription_token: str


class SubscriptionPreviewResponse(BaseModel):
    orchestration_id: str
    yaml: str
    subscription_url: str | None
    aliases: list[str]


class TokenResponse(BaseModel):
    subscription_token: str
    subscription_url: str
    token_hint: str
