from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class UserBase(BaseModel):
    username: str
    email: str

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    is_active: bool
    role: str
    
    class Config:
        orm_mode = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class CommandBase(BaseModel):
    name: str
    description: Optional[str] = None
    command_template: str
    is_safe: bool = False
    requires_confirmation: bool = True

class CommandCreate(CommandBase):
    pass

class Command(CommandBase):
    id: int

    class Config:
        orm_mode = True

class AuditLogBase(BaseModel):
    command_executed: str
    status: str

class AuditLogCreate(AuditLogBase):
    user_id: int

class AuditLog(AuditLogBase):
    id: int
    timestamp: datetime
    user_id: int

    class Config:
        orm_mode = True

