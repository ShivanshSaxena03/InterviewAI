from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
import jwt
import uuid
from datetime import datetime, timedelta
from app.database import get_db
from app.models import User, Organization, Role
from app.config import settings

router = APIRouter()

class LoginRequest(BaseModel):
    email: EmailStr

class RegisterRequest(BaseModel):
    email: EmailStr
    name: str
    organizationName: str
    role: str = "ORGANIZATION_ADMIN"

@router.post("/register")
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    # Check if user exists
    user_res = await db.execute(select(User).where(User.email == payload.email))
    if user_res.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="User already registered")

    # Create Organization
    org = Organization(
        id=str(uuid.uuid4()),
        name=payload.organizationName
    )
    db.add(org)
    await db.flush()

    # Create User
    user = User(
        id=str(uuid.uuid4()),
        email=payload.email,
        name=payload.name,
        role=payload.role,
        organizationId=org.id
    )
    db.add(user)
    await db.commit()
    
    return {"message": "Registration successful", "userId": user.id, "orgId": org.id}

@router.post("/login")
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()
    if not user:
        # Create a default user & organization automatically to make local setup zero-effort!
        org_id = str(uuid.uuid4())
        org = Organization(id=org_id, name="InterviewAI Demo Inc.")
        db.add(org)
        await db.flush()
        
        user = User(
            id=str(uuid.uuid4()),
            email=payload.email,
            name=payload.email.split("@")[0].title(),
            role=Role.ORGANIZATION_ADMIN,
            organizationId=org_id
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

    # Generate JWT token
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token_payload = {
        "sub": user.id,
        "role": user.role,
        "orgId": user.organizationId,
        "email": user.email,
        "name": user.name,
        "exp": expire
    }
    
    token = jwt.encode(token_payload, settings.JWT_SECRET, algorithm=settings.ALGORITHM)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role,
            "organizationId": user.organizationId
        }
    }
