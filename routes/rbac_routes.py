"""
RBAC Routes - Role and Permission Management Endpoints
"""

from fastapi import APIRouter, HTTPException, status, Query, Depends
from typing import List

from models.rbac_model import (
    PermissionCreate, PermissionResponse,
    RoleCreate, RoleUpdate, RoleResponse, RolePermissionAssign, RoleSimpleResponse,
)
from services.rbac_service import PermissionService, RoleService
from dependencies.rbac_dependencies import require_permission, get_current_user

router = APIRouter(prefix="/api/rbac", tags=["rbac"])


# ============================================================================
# PERMISSION ENDPOINTS
# ============================================================================

@router.post("/permissions", response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
async def create_permission(
    permission_data: PermissionCreate,
    current_user: dict = Depends(require_permission("manage_permissions"))
):
    """
    Create a new permission (Superadmin/Manager only)
    
    Required permission: manage_permissions
    """
    try:
        permission = await PermissionService.create_permission(permission_data)
        return permission
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating permission: {str(e)}"
        )


@router.get("/permissions")
async def get_all_permissions(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
    current_user: dict = Depends(get_current_user)  # Authentication required
):
    """
    Get all permissions (Paginated)
    
    Accessible to authenticated users with appropriate role
    """
    try:
        from database.connection import get_database as db_getter
        database = db_getter()
        skip = (page - 1) * limit
        permissions = await PermissionService.get_all_permissions(skip=skip, limit=limit)
        total = len(permissions)  # Approximate
        
        # Convert ObjectId to string in each permission
        formatted_permissions = [
            {**p, "_id": str(p["_id"])} for p in permissions
        ]
        
        return {
            "permissions": formatted_permissions,
            "total": total,
            "page": page,
            "limit": limit
        }
    except Exception as e:
        import traceback
        print(f"Error in get_all_permissions: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching permissions: {str(e)}"
        )


@router.get("/permissions/{permission_id}", response_model=PermissionResponse)
async def get_permission(
    permission_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific permission by ID"""
    try:
        permission = await PermissionService.get_permission_by_id(permission_id)
        if not permission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Permission not found"
            )
        return permission
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching permission: {str(e)}"
        )


@router.delete("/permissions/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_permission(
    permission_id: str,
    current_user: dict = Depends(require_permission("manage_permissions"))
):
    """Delete a permission (Superadmin/Manager only)"""
    try:
        deleted = await PermissionService.delete_permission(permission_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Permission not found"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting permission: {str(e)}"
        )


# ============================================================================
# ROLE ENDPOINTS
# ============================================================================

@router.post("/roles", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    role_data: RoleCreate,
    current_user: dict = Depends(require_permission("manage_roles"))
):
    """
    Create a new role (Superadmin only)
    
    Required permission: manage_roles
    """
    try:
        # Check if role name already exists
        existing_role = await RoleService.get_role_by_name(role_data.name)
        if existing_role:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Role '{role_data.name}' already exists"
            )

        role = await RoleService.create_role(role_data, is_builtin=False)
        return role
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating role: {str(e)}"
        )


@router.get("/roles")
async def get_all_roles(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
    current_user: dict = Depends(get_current_user)
):
    """
    Get all roles with their permissions
    
    Accessible to authenticated users
    """
    try:
        from database.connection import get_database as db_getter
        database = db_getter()
        skip = (page - 1) * limit
        roles = await RoleService.get_all_roles(skip=skip, limit=limit)
        total = len(roles)  # Approximate
        
        return {
            "roles": [r.model_dump() if hasattr(r, 'model_dump') else (r.dict() if hasattr(r, 'dict') else r) for r in roles],
            "total": total,
            "page": page,
            "limit": limit
        }
    except Exception as e:
        import traceback
        print(f"Error in get_all_roles: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching roles: {str(e)}"
        )


@router.get("/roles/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific role by ID"""
    try:
        role = await RoleService.get_role_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
        return role
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching role: {str(e)}"
        )


@router.put("/roles/{role_id}", response_model=RoleResponse)
async def update_role(
    role_id: str,
    role_data: RoleUpdate,
    current_user: dict = Depends(require_permission("manage_roles"))
):
    """
    Update a role (Superadmin only)
    
    Cannot update built-in roles
    """
    try:
        role = await RoleService.update_role(role_id, role_data)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found or cannot update built-in role"
            )
        return role
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating role: {str(e)}"
        )


@router.put("/roles/{role_id}/permissions", response_model=RoleResponse)
async def assign_permissions_to_role(
    role_id: str,
    permission_assign: RolePermissionAssign,
    current_user: dict = Depends(require_permission("manage_roles"))
):
    """
    Assign or update permissions for a role (Superadmin only)
    
    Replaces all existing permissions with the provided list
    """
    try:
        role = await RoleService.assign_permissions_to_role(role_id, permission_assign)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
        return role
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error assigning permissions: {str(e)}"
        )


@router.delete("/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_role(
    role_id: str,
    current_user: dict = Depends(require_permission("manage_roles"))
):
    """
    Delete a role (Superadmin only)
    
    Cannot delete built-in roles
    """
    try:
        deleted = await RoleService.delete_role(role_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found or cannot delete built-in role"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting role: {str(e)}"
        )
