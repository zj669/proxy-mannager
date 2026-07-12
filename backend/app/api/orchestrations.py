from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.db import get_db
from ..core.errors import DomainError
from ..models import Orchestration
from ..schemas import (
    OrchestrationCreateRequest,
    OrchestrationCreateResponse,
    OrchestrationRead,
    OrchestrationUpdateRequest,
    SubscriptionPreviewResponse,
    TokenResponse,
)
from ..services.catalog import (
    create_orchestration,
    get_orchestration,
    node_to_payload,
    orchestration_url,
    render_subscription,
    rotate_token,
    update_orchestration,
)

router = APIRouter(prefix="/orchestrations", tags=["orchestrations"])


def orchestration_to_payload(orchestration: Orchestration) -> dict:
    ordered_links = sorted(orchestration.node_links, key=lambda link: link.position)
    return {
        "id": orchestration.id,
        "name": orchestration.name,
        "description": orchestration.description,
        "token_hint": orchestration.token_hint,
        "subscription_url": None,
        "nodes": [node_to_payload(link.node) for link in ordered_links],
        "created_at": orchestration.created_at,
        "updated_at": orchestration.updated_at,
    }


@router.get("", response_model=list[OrchestrationRead], response_model_exclude_none=True)
def list_orchestrations(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(Orchestration).order_by(Orchestration.created_at.desc())).all()
    return [orchestration_to_payload(row) for row in rows]


@router.post("", response_model=OrchestrationCreateResponse, status_code=status.HTTP_201_CREATED)
def create(payload: OrchestrationCreateRequest, db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    orchestration, token = create_orchestration(db, settings, payload.name, payload.description, payload.node_ids)
    result = orchestration_to_payload(orchestration)
    result["subscription_token"] = token
    result["subscription_url"] = orchestration_url(settings, token)
    return result


@router.get("/{orchestration_id}", response_model=OrchestrationRead, response_model_exclude_none=True)
def get(orchestration_id: str, db: Session = Depends(get_db)) -> dict:
    return orchestration_to_payload(get_orchestration(db, orchestration_id))


@router.patch("/{orchestration_id}", response_model=OrchestrationRead, response_model_exclude_none=True)
def update(orchestration_id: str, payload: OrchestrationUpdateRequest, db: Session = Depends(get_db)) -> dict:
    orchestration = update_orchestration(
        db, orchestration_id, payload.name, payload.description, payload.node_ids
    )
    return orchestration_to_payload(orchestration)


@router.delete("/{orchestration_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(orchestration_id: str, db: Session = Depends(get_db)) -> Response:
    orchestration = get_orchestration(db, orchestration_id)
    db.delete(orchestration)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{orchestration_id}/token", response_model=TokenResponse)
def rotate(orchestration_id: str, db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    orchestration, token = rotate_token(db, settings, orchestration_id)
    return {
        "subscription_token": token,
        "subscription_url": orchestration_url(settings, token),
        "token_hint": orchestration.token_hint,
    }


@router.get("/{orchestration_id}/preview", response_model=SubscriptionPreviewResponse)
def preview(orchestration_id: str, db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    orchestration = get_orchestration(db, orchestration_id)
    rendered, aliases = render_subscription(orchestration, settings)
    return {
        "orchestration_id": orchestration.id,
        "yaml": rendered,
        "subscription_url": None,
        "aliases": aliases,
    }
