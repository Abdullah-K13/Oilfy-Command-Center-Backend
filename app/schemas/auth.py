from pydantic import BaseModel, EmailStr, Field

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., description="JWT refresh token")

class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
