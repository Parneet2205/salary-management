from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.ask import AskRequest, AskResponse
from app.services.ask import ask

router = APIRouter(tags=["ask"])


@router.post("/ask")
def ask_about_pay(request: AskRequest, db: Annotated[Session, Depends(get_db)]) -> AskResponse:
    return ask(db, request.question)
