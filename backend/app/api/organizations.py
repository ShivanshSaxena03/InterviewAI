from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, Any, List
import uuid

from app.database import get_db
from app.models import Organization, User, Subscription, Role
from app.core.security import get_current_user
from app.services.s3_storage import storage_service

router = APIRouter()

@router.get("/me")
async def get_my_organization(
    db: AsyncSession = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    org_id = current_user.get("organizationId")
    if not org_id:
        raise HTTPException(status_code=400, detail="User has no organization")

    org_res = await db.execute(select(Organization).where(Organization.id == org_id))
    org = org_res.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Fetch Subscription
    sub_res = await db.execute(select(Subscription).where(Subscription.organizationId == org_id))
    subscription = sub_res.scalar_one_or_none()
    
    # Fetch team members count
    team_res = await db.execute(select(User).where(User.organizationId == org_id))
    members = team_res.scalars().all()

    return {
        "id": org.id,
        "name": org.name,
        "logoUrl": org.logoUrl,
        "stripeId": org.stripeId,
        "subscription": {
            "planType": subscription.planType if subscription else "FREE",
            "status": subscription.status if subscription else "ACTIVE",
            "interviewsCount": subscription.interviewsCount if subscription else 0,
            "teamLimit": 5 if (subscription and subscription.planType == "FREE") else (20 if subscription and subscription.planType == "PRO" else 999)
        },
        "members": [{"id": u.id, "name": u.name, "email": u.email, "role": u.role} for u in members]
    }

@router.post("/logo")
async def upload_logo(
    logo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    org_id = current_user.get("organizationId")
    if not org_id:
         raise HTTPException(status_code=400, detail="User has no organization")

    logo_filename = f"logos/{org_id}_{logo.filename}"
    local_logo_path = storage_service.get_local_path(logo_filename)
    
    with open(local_logo_path, "wb") as f:
        f.write(await logo.read())
        
    logo_url = storage_service.upload_file(local_logo_path, logo_filename)

    org_res = await db.execute(select(Organization).where(Organization.id == org_id))
    org = org_res.scalar_one_or_none()
    if org:
        org.logoUrl = logo_url
        await db.commit()

    return {"logoUrl": logo_url}

@router.post("/invite")
async def invite_team_member(
    payload: Dict[str, str], # {"email": "recruiter@org.com", "name": "Recruiter"}
    db: AsyncSession = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    org_id = current_user.get("organizationId")
    email = payload.get("email")
    name = payload.get("name", "")
    
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
        
    # Check if user already exists
    user_res = await db.execute(select(User).where(User.email == email))
    if user_res.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="User with this email is already registered")

    # Invite user (create a pending recruiter profile)
    new_user = User(
        id=str(uuid.uuid4()),
        email=email,
        name=name,
        role=Role.RECRUITER,
        organizationId=org_id
    )
    db.add(new_user)
    await db.commit()
    
    return {"message": "User invited successfully"}
