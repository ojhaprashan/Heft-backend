"""
Pydantic models for Role-Based Access Control (RBAC)
Defines models for Roles, Permissions, and their relationships
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ============================================================================
# PERMISSION MODELS
# ============================================================================

class PermissionBase(BaseModel):
    """Base permission model"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    resource: str = Field(..., min_length=1, max_length=50)  # e.g., "users", "inventory"
    action: str = Field(..., min_length=1, max_length=50)  # e.g., "create", "read", "update", "delete"
    menu_path: Optional[str] = Field(None, max_length=200)  # e.g., "/dashboard/inventory", "/admin/users"


class PermissionCreate(PermissionBase):
    """Model for creating a new permission"""
    pass


class PermissionResponse(PermissionBase):
    """Model for permission response"""
    id: str = Field(alias="_id")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# ROLE MODELS
# ============================================================================

class RoleBase(BaseModel):
    """Base role model"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    is_builtin: bool = False  # Built-in roles cannot be deleted


class RoleCreate(RoleBase):
    """Model for creating a new role"""
    permission_ids: List[str] = Field(default_factory=list)  # List of permission IDs to assign


class RoleUpdate(BaseModel):
    """Model for updating a role"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)


class RolePermissionAssign(BaseModel):
    """Model for assigning permissions to a role"""
    permission_ids: List[str] = Field(..., min_items=0)


class RoleResponse(RoleBase):
    """Model for role response with permissions details"""
    id: str = Field(alias="_id")
    permission_ids: List[str] = Field(default_factory=list)
    permissions: Optional[List[PermissionResponse]] = Field(default_factory=list)  # Populated via aggregation
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


class RoleSimpleResponse(RoleBase):
    """Simplified role response (without permissions)"""
    id: str = Field(alias="_id")
    permission_ids: List[str] = Field(default_factory=list)
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# ENHANCED USER MODELS WITH RBAC
# ============================================================================

class UserBase(BaseModel):
    """Base user model with common fields"""
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5, max_length=100)
    name: Optional[str] = Field(None, max_length=100)


class UserCreate(UserBase):
    """Model for user creation by admin"""
    password: str = Field(..., min_length=8)
    role_id: str = Field(...)  # Role ID must be provided during creation


class UserUpdate(BaseModel):
    """Model for updating user information"""
    email: Optional[str] = Field(None, min_length=5, max_length=100)
    name: Optional[str] = Field(None, max_length=100)


class UserRoleAssign(BaseModel):
    """Model for assigning a role to a user"""
    role_id: str = Field(...)


class UserResponse(UserBase):
    """Model for user response"""
    id: str = Field(alias="_id")
    role_id: str
    role_name: Optional[str] = None
    is_active: bool = True
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


class UserDetailResponse(UserResponse):
    """Detailed user response with role and permissions"""
    role: Optional[RoleSimpleResponse] = None
    permissions: Optional[List[PermissionResponse]] = Field(default_factory=list)


class UserProfile(BaseModel):
    """User profile for /auth/me endpoint"""
    id: str = Field(alias="_id")
    username: str
    email: str
    name: Optional[str] = None
    role_id: str
    role_name: str
    permissions: List[str] = Field(default_factory=list)  # List of permission names user has
    menus: List[dict] = Field(default_factory=list)  # Grouped menus with permissions

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# MENU AND PERMISSION RESPONSE MODELS
# ============================================================================

class MenuPermission(BaseModel):
    """A permission associated with a menu item"""
    permission_id: str
    permission_name: str
    resource: str
    action: str


class MenuItem(BaseModel):
    """Menu item model"""
    path: str
    label: str
    permissions: List[MenuPermission] = Field(default_factory=list)
    children: Optional[List["MenuItem"]] = None


# Update forward reference for nested MenuItem
MenuItem.model_rebuild()


class UserMenusResponse(BaseModel):
    """Response containing user's accessible menus"""
    menus: List[MenuItem] = Field(default_factory=list)
    permissions: List[str] = Field(default_factory=list)  # Flat list of permission names


# ============================================================================
# PREDEFINED ENUM FOR BUILT-IN ROLES
# ============================================================================

class BuiltInRole(str, Enum):
    """Built-in role names"""
    SUPERADMIN = "superadmin"
    MANAGER = "manager"
