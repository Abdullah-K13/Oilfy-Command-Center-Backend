from pydantic import BaseModel, EmailStr

class UserRead(BaseModel):
    id: int
    email: EmailStr
    full_name: str | None = None
    is_superuser: bool

    class Config:
        from_attributes = True
