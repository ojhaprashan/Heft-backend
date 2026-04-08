"""
Pydantic models for User Authentication
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime


class UserBase(BaseModel):
    """Base user model with common fields"""
    username: str = Field(..., min_length=3, max_length=50)
    email: Optional[str] = None


class UserCreate(UserBase):
    """Model for user registration/creation"""
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    """Model for user login"""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8)


class PermissionInfo(BaseModel):
    """Permission information in user response"""
    id: str = Field(alias="_id")
    name: str
    resource: str
    action: str
    description: Optional[str] = None

    model_config = ConfigDict(populate_by_name=True)


class RoleInfo(BaseModel):
    """Role information in user response"""
    id: str = Field(alias="_id")
    name: str
    description: Optional[str] = None
    permission_ids: List[str] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)


class UserResponse(UserBase):
    """Model for user response (without password)"""
    id: str = Field(alias="_id")
    name: Optional[str] = None
    role: Optional[RoleInfo] = None  # Full role object with permissions
    role_id: Optional[str] = None
    role_name: Optional[str] = None  # Simple role name fallback
    permissions: List[PermissionInfo] = Field(default_factory=list)  # User's actual permissions
    createdAt: datetime
    updatedAt: datetime

    model_config = ConfigDict(populate_by_name=True)


class TokenResponse(BaseModel):
    """Model for JWT token response"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    expires_in: int


class TokenPayload(BaseModel):
    """Model for JWT token payload"""
    sub: str  # user ID
    username: str
    email: Optional[str] = None
    role_name: str  # role name (e.g., "superadmin", "manager")
    role_id: Optional[str] = None  # MongoDB role ID
