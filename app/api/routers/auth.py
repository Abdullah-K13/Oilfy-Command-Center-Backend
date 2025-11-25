from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_session
from app.schemas.auth import LoginRequest, TokenPair, RefreshRequest
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/login", response_model=TokenPair)
async def login(data: LoginRequest, session: AsyncSession = Depends(get_session)):
    svc = AuthService(session)
    user = await svc.authenticate_user(data.email, data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return await svc.issue_tokens_for(user)

# NEW: OAuth2 Password Flow token endpoint for Swagger UI
@router.post("/token", response_model=TokenPair)
async def token(form: OAuth2PasswordRequestForm = Depends(), session: AsyncSession = Depends(get_session)):
    svc = AuthService(session)
    # OAuth2PasswordRequestForm uses "username" for the email field
    user = await svc.authenticate_user(form.username, form.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return await svc.issue_tokens_for(user)

@router.post("/refresh", response_model=TokenPair)
async def refresh(data: RefreshRequest, session: AsyncSession = Depends(get_session)):
    svc = AuthService(session)
    tokens = await svc.rotate_refresh_token(data.refresh_token)
    if not tokens:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    return tokens

@router.post("/logout")
async def logout(data: RefreshRequest, session: AsyncSession = Depends(get_session)):
    svc = AuthService(session)
    await svc.revoke_refresh_token(data.refresh_token)
    return {"ok": True}
