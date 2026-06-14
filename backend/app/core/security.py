import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings

security_scheme = HTTPBearer()

def verify_jwt_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        # Decodes the HS256 signed token
        # If running in production with real NextAuth, NextAuth will pass this JWT
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme)
) -> Dict[str, Any]:
    token = credentials.credentials
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Payload must contain at least 'sub' (userId), 'role', and 'orgId'
    user_id: str = payload.get("sub")
    role: str = payload.get("role")
    org_id: Optional[str] = payload.get("orgId")
    
    if not user_id or not role:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    return {
        "id": user_id,
        "role": role,
        "organizationId": org_id,
        "email": payload.get("email"),
        "name": payload.get("name")
    }

# Role checker class to enforce Role-Based Access Control (RBAC)
class RoleChecker:
    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        if current_user["role"] not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User role {current_user['role']} is not authorized. Allowed: {self.allowed_roles}"
            )
        return current_user
