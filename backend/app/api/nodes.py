from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.db import get_db
from ..core.errors import DomainError
from ..models import ProxyNode
from ..schemas import NodeImportRequest, NodeImportResponse, NodePatchRequest, NodeRead
from ..services.catalog import create_node, node_to_payload
from ..services.vless import parse_vless_uri

router = APIRouter(prefix="/nodes", tags=["nodes"])


@router.get("", response_model=list[NodeRead], response_model_exclude_none=True)
def list_nodes(db: Session = Depends(get_db)) -> list[dict]:
    nodes = db.scalars(select(ProxyNode).order_by(ProxyNode.created_at.desc())).all()
    return [node_to_payload(node) for node in nodes]


@router.post("/import", response_model=NodeImportResponse, status_code=status.HTTP_201_CREATED)
def import_node(payload: NodeImportRequest, response: Response, db: Session = Depends(get_db)) -> dict:
    parsed = parse_vless_uri(payload.uri)
    node, created = create_node(db, parsed)
    if not created:
        response.status_code = status.HTTP_200_OK
    return {"node": node_to_payload(node, include_source=True), "created": created}


@router.get("/{node_id}", response_model=NodeRead)
def get_node(node_id: str, db: Session = Depends(get_db)) -> dict:
    node = db.get(ProxyNode, node_id)
    if not node:
        raise DomainError("node_not_found", "节点不存在", status_code=404, field="id")
    return node_to_payload(node, include_source=True)


@router.patch("/{node_id}", response_model=NodeRead)
def update_node(node_id: str, payload: NodePatchRequest, db: Session = Depends(get_db)) -> dict:
    node = db.get(ProxyNode, node_id)
    if not node:
        raise DomainError("node_not_found", "节点不存在", status_code=404, field="id")
    if payload.name is not None:
        node.name = payload.name.strip()
    if payload.enabled is not None:
        node.enabled = payload.enabled
    db.commit()
    db.refresh(node)
    return node_to_payload(node, include_source=True)


@router.delete("/{node_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_node(node_id: str, db: Session = Depends(get_db)) -> Response:
    node = db.get(ProxyNode, node_id)
    if not node:
        raise DomainError("node_not_found", "节点不存在", status_code=404, field="id")
    if node.orchestration_links:
        raise DomainError("node_in_use", "节点仍被编排使用，不能删除", status_code=409, field="id")
    db.delete(node)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
