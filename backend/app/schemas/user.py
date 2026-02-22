from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.models.user import RoleEnum


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: RoleEnum
    created_at: datetime

    class Config:
        from_attributes = True
