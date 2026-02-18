from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from .. import crud, models, schemas, database, auth

router = APIRouter(
    prefix="/audit",
    tags=["audit"],
)


@router.get("/", response_model=List[schemas.AuditLog])
def read_audit_logs(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_active_user),
):
    return crud.get_audit_logs(db, skip=skip, limit=limit)


@router.post("/", response_model=schemas.AuditLog)
def create_audit_log(
    log: schemas.AuditLogBase,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_active_user),
):
    """
    Create an audit log entry for the current authenticated user.
    The client only needs to send command_executed and status; user_id comes from the token.
    """
    log_with_user = schemas.AuditLogCreate(user_id=current_user.id, **log.dict())
    return crud.create_audit_log(db, audit_log=log_with_user)
