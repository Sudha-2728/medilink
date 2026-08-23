import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import LoginRequest, ServiceTokenRequest, TokenResponse, UserCreate, UserOut
from app.core.config import settings
from app.core.db import get_db, set_request_tenant
from app.core.jwt import issue_service_token, issue_user_access_token
from app.core.keycloak_client import create_keycloak_user, verify_password
from app.core.security import get_current_claims, tenant_scoped_db
from app.models.user import User

router = APIRouter()


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    """Provisions a user in Keycloak + the local identity DB. Called by tenant-service
    during onboarding, or by hospital-admin self-service flows via the gateway."""
    keycloak_id = create_keycloak_user(
        payload.email, payload.password, str(payload.tenant_id), payload.first_name, payload.last_name
    )

    set_request_tenant(db, str(payload.tenant_id))
    user = User(
        id=uuid.uuid4(),
        tenant_id=payload.tenant_id,
        keycloak_id=keycloak_id,
        email=payload.email,
        user_type=payload.user_type,
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    try:
        verify_password(payload.email, payload.password)
    except Exception:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")

    user = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")

    token = issue_user_access_token(str(user.id), str(user.tenant_id), user.role, user.user_type)
    return TokenResponse(access_token=token, expires_in=settings.jwt_access_token_ttl_seconds)


@router.post("/auth/service-token", response_model=TokenResponse)
def service_token(payload: ServiceTokenRequest):
    """Issues a short-lived service-to-service JWT. In production this endpoint is
    restricted to intra-cluster network policy + mTLS, not exposed via api-gateway."""
    token = issue_service_token(payload.source_service, payload.target_service)
    return TokenResponse(access_token=token, expires_in=settings.jwt_service_token_ttl_seconds)


@router.get("/users/me", response_model=UserOut)
def get_me(claims: dict = Depends(get_current_claims), db: Session = Depends(tenant_scoped_db)):
    user = db.get(User, uuid.UUID(claims["sub"]))
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user
