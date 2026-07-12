from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.db import get_db
from ..services.catalog import get_orchestration_by_token, render_subscription

router = APIRouter(tags=["subscriptions"])


@router.get("/subscriptions/{token}.yaml")
def get_subscription(token: str, db: Session = Depends(get_db)) -> Response:
    orchestration = get_orchestration_by_token(db, token)
    rendered, _aliases = render_subscription(orchestration, get_settings())
    return Response(content=rendered, media_type="text/yaml")
