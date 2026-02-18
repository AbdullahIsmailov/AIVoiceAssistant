from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from .. import crud, models, schemas, database, auth

router = APIRouter(
    prefix="/commands",
    tags=["commands"],
)

@router.get("/", response_model=List[schemas.Command])
def read_commands(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_active_user)):
    commands = crud.get_commands(db, skip=skip, limit=limit)
    return commands

@router.post("/", response_model=schemas.Command)
def create_command(command: schemas.CommandCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_active_user)):
    return crud.create_command(db=db, command=command)
