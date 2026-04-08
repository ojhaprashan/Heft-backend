"""
RBAC Authorization Dependencies (Middleware)
Provides FastAPI dependencies for authorization and permission checking
"""

from fastapi import Depends, HTTPException, status, Header
from typing import Optional
from bson.objectid import ObjectId
import jwt
from os import getenv
from dotenv import load_dotenv

from database.connection import get_database
from services.rbac_service import RBACService
from models.rbac_model import UserProfile, UserMenusResponse

load_dotenv()

# JWT Configuration
JWT_SECRET = getenv("JWT_SECRET", "your-secret-key-change-in-production")
JWT_ALGORITHM = getenv("JWT_ALGORITHM", "HS256")


async def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    """
    Dependency to verify JWT token and extract current user
    Returns the decoded token payload with user info
    
    Raises:
        HTTPException: 401 Unauthorized if token is invalid or expired
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        # Extract token from "Bearer <token>" format
        parts = authorization.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header format",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        token = parts[1]
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        role_id: str = payload.get("role_id")
        role_name: str = payload.get("role_name", "")

        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing user ID",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return {
            "user_id": user_id,
            "username": payload.get("username", ""),
            "email": payload.get("email", ""),
            "role_id": role_id,
            "role_name": role_name,
            "token": token,
        }
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication error: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user_profile(
    current_user: dict = Depends(get_current_user),
) -> UserProfile:
    """
    Dependency to get current user's full profile with permissions
    
    Raises:
        HTTPException: 401 Unauthorized if user not found
    """
    try:
        database = get_database()
        user = await database["users"].find_one({"_id": ObjectId(current_user["user_id"])})
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Get user's permissions
        permissions = await RBACService.get_user_permissions(current_user["role_id"])

        menus_response = await RBACService.get_user_menus(current_user["role_id"])

        return UserProfile(
            _id=str(user["_id"]),
            username=user["username"],
            email=user["email"],
            name=user.get("name"),
            role_id=current_user["role_id"],
            role_name=current_user["role_name"],
            permissions=permissions,
            menus=[menu.dict() for menu in menus_response.menus],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Error fetching user profile: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_permission(required_permission: str):
    """
    FastAPI dependency factory for permission checking
    Ensures the user has the required permission before accessing the endpoint
    
    Usage:
        @router.get("/protected")
        async def protected_endpoint(current_user: dict = Depends(require_permission("create_user"))):
            return {"message": "You have permission"}
    
    Args:
        required_permission: The permission name to check (e.g., "create_user", "view_inventory")
    
    Raises:
        HTTPException: 403 Forbidden if user lacks the permission
    """

    async def permission_checker(current_user: dict = Depends(get_current_user)) -> dict:
        """Inner dependency that checks permission"""
        try:
            # Superadmin always has all permissions
            if current_user["role_name"].lower() == "superadmin":
                return current_user

            # Check if user has the required permission
            has_permission = await RBACService.check_permission(
                current_user["role_id"], required_permission
            )

            if not has_permission:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient permissions. Required: '{required_permission}'",
                )

            return current_user
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission check failed: {str(e)}",
            )

    return permission_checker


def require_role(required_role: str):
    """
    FastAPI dependency factory for role checking
    Ensures the user has the required role
    
    Usage:
        @router.post("/admin-only")
        async def admin_endpoint(current_user: dict = Depends(require_role("superadmin"))):
            return {"message": "Admin access granted"}
    
    Args:
        required_role: The role name to check (e.g., "superadmin", "admin")
    
    Raises:
        HTTPException: 403 Forbidden if user doesn't have the role
    """

    async def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        """Inner dependency that checks role"""
        if current_user["role_name"].lower() != required_role.lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient role. Required: '{required_role}'",
            )
        return current_user

    return role_checker


async def get_optional_current_user(
    authorization: Optional[str] = Header(None),
) -> Optional[dict]:
    """
    Optional version of get_current_user
    Returns None if no token is provided, raises error if token is invalid
    
    Useful for endpoints that work for both authenticated and unauthenticated users
    """
    if authorization is None:
        return None

    return await get_current_user(authorization)


def require_resource_permission(resource: str, action: str):
    """
    FastAPI dependency factory for resource + action permission checking
    Ensures the user has the required permission for a specific resource and action
    
    Usage:
        @router.post("/customers")
        async def create_customer(
            current_user: dict = Depends(require_resource_permission("customers", "create"))
        ):
            return {"message": "Customer created"}
    
    Args:
        resource: The resource name (e.g., "customers", "inventory", "quotations")
        action: The action type (e.g., "read", "create", "update", "delete")
    
    Raises:
        HTTPException: 403 Forbidden if user lacks the permission
    """

    async def resource_permission_checker(current_user: dict = Depends(get_current_user)) -> dict:
        """Inner dependency that checks resource + action permission"""
        try:
            # Superadmin always has all permissions
            if current_user["role_name"].lower() == "superadmin":
                return current_user

            database = get_database()
            
            # Get user's role
            role = await database["roles"].find_one(
                {"_id": ObjectId(current_user["role_id"])}
            )
            
            if not role:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="User role not found",
                )
            
            # Get all permission IDs for this role
            role_permission_ids = role.get("permission_ids", [])
            
            # Get all permissions for this role and check for resource + action match
            permissions = await database["permissions"].find(
                {"_id": {"$in": role_permission_ids}}
            ).to_list(length=None)
            
            # Check if any permission matches the required resource and action
            has_permission = any(
                perm.get("resource") == resource and perm.get("action") == action
                for perm in permissions
            )
            
            if not has_permission:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient permissions. Required: {resource}/{action}",
                )
            
            return current_user
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission check failed: {str(e)}",
            )

    return resource_permission_checker
