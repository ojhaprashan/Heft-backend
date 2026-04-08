"""
User Management Routes with RBAC
"""

from fastapi import APIRouter, HTTPException, status, Query, Depends
from typing import List
from bson.objectid import ObjectId
from datetime import datetime
import bcrypt

from database.connection import get_database
from models.rbac_model import (
    UserCreate, UserUpdate, UserResponse, UserRoleAssign, UserDetailResponse
)
from services.rbac_service import RoleService, RBACService
from dependencies.rbac_dependencies import require_resource_permission, get_current_user, get_current_user_profile

router = APIRouter(prefix="/api/users", tags=["users"])


# ============================================================================
# USER MANAGEMENT ENDPOINTS
# ============================================================================

@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    current_user: dict = Depends(require_resource_permission("users", "create"))
):
    """
    Create a new user (Requires users/create permission)
    
    Created user will have the specified role assigned
    """
    try:
        # 🚨 FIX: Initialize database connection
        database = get_database()
        
        # Check if user already exists
        existing_user = await database["users"].find_one(
            {"$or": [{"username": user_data.username}, {"email": user_data.email}]}
        )
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username or email already exists"
            )

        # Verify role exists
        role_exists = await RoleService.role_exists(user_data.role_id)
        if not role_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role ID"
            )

        role = await database["roles"].find_one({"_id": ObjectId(user_data.role_id)})

        # Hash password
        password_hash = bcrypt.hashpw(user_data.password.encode(), bcrypt.gensalt())

        # Create user document
        user_doc = {
            "username": user_data.username,
            "email": user_data.email,
            "name": user_data.name,
            "password": password_hash,
            "role_id": user_data.role_id,
            "is_active": True,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
        }

        result = await database["users"].insert_one(user_doc)
        user_doc["_id"] = result.inserted_id

        return UserResponse(
            _id=str(user_doc["_id"]),
            username=user_doc["username"],
            email=user_doc["email"],
            name=user_doc["name"],
            role_id=user_doc["role_id"],
            role_name=role.get("name") if role else "Unknown",
            is_active=user_doc["is_active"],
            created_at=user_doc["createdAt"],
            updated_at=user_doc["updatedAt"],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating user: {str(e)}"
        )


@router.get("")
async def get_all_users(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    is_active: bool = Query(None),
    current_user: dict = Depends(require_resource_permission("users", "read"))
):
    """
    Get all users (Requires users/read permission)
    
    Supports optional filtering by active status
    """
    try:
        database = get_database()
        skip = (page - 1) * limit
        
        # Exclude the currently logged-in user from the list
        query = {"_id": {"$ne": ObjectId(current_user["user_id"])}}
        
        if is_active is not None:
            query["is_active"] = is_active

        cursor = database["users"].find(query).skip(skip).limit(limit)
        users = await cursor.to_list(length=limit)

        # Enrich with role names
        response_users = []
        for user in users:
            role_id = user.get("role_id")
            role = None
            if role_id:
                try:
                    role = await database["roles"].find_one({"_id": ObjectId(role_id)})
                except Exception as e:
                    print(f"Error fetching role {role_id}: {e}")
                    role = None
            
            response_users.append(
                {
                    "id": str(user["_id"]),
                    "username": user["username"],
                    "email": user["email"],
                    "name": user.get("name"),
                    "role_id": role_id,
                    "role_name": role.get("name") if role else "Unknown",
                    "is_active": user.get("is_active", True),
                    "createdAt": user["createdAt"].isoformat() if user.get("createdAt") else None,
                    "updatedAt": user["updatedAt"].isoformat() if user.get("updatedAt") else None,
                }
            )

        # Get total count
        total = await database["users"].count_documents(query)
        
        return {
            "users": response_users,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": (total + limit - 1) // limit
        }
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error in get_all_users: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching users: {str(e)}"
        )


@router.get("/{user_id}", response_model=UserDetailResponse)
async def get_user(
    user_id: str,
    current_user: dict = Depends(require_resource_permission("users", "read"))
):
    """Get a specific user with their role and permissions"""
    try:
        user_detail = await RBACService.get_user_with_permissions(user_id)
        if not user_detail:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return user_detail
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching user: {str(e)}"
        )


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_data: UserUpdate,
    current_user: dict = Depends(get_current_user)  # Any authenticated user
):
    """
    Update user profile (Users can update their own profile, admins can update any)
    
    Regular users can only update their own profile
    """
    try:
        # 🚨 FIX: Initialize database connection
        database = get_database()
        
        # Check authorization: user can update own profile or admin can update any
        if current_user["user_id"] != user_id and current_user["role_name"].lower() not in ["superadmin", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only update your own profile"
            )

        update_doc = {"updatedAt": datetime.utcnow()}
        if user_data.email:
            update_doc["email"] = user_data.email
        if user_data.name is not None:
            update_doc["name"] = user_data.name

        result = await database["users"].find_one_and_update(
            {"_id": ObjectId(user_id)},
            {"$set": update_doc},
            return_document=True,
        )

        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        role = await database["roles"].find_one({"_id": ObjectId(result["role_id"])})

        return UserResponse(
            _id=str(result["_id"]),
            username=result["username"],
            email=result["email"],
            name=result.get("name"),
            role_id=result["role_id"],
            role_name=role.get("name") if role else "Unknown",
            is_active=result.get("is_active", True),
            created_at=result["createdAt"],
            updated_at=result["updatedAt"],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating user: {str(e)}"
        )


@router.put("/{user_id}/role", response_model=UserResponse)
async def assign_user_role(
    user_id: str,
    role_assign: UserRoleAssign,
    current_user: dict = Depends(require_resource_permission("users", "assign_role"))
):
    """
    Assign a role to a user (Requires users/assign_role permission)
    
    Cannot assign roles to superadmin users unless you are superadmin
    """
    try:
        # 🚨 FIX: Initialize database connection
        database = get_database()
        
        # Get the user
        user = await database["users"].find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Get current user's role
        current_user_role = await database["roles"].find_one(
            {"_id": ObjectId(current_user["role_id"])}
        )

        # Get the user's current role
        user_current_role = await database["roles"].find_one(
            {"_id": ObjectId(user["role_id"])}
        )

        # Only superadmin can assign/modify superadmin roles
        if user_current_role and user_current_role.get("name", "").lower() == "superadmin":
            if current_user_role.get("name", "").lower() != "superadmin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only superadmin can modify superadmin user roles"
                )

        # Verify new role exists
        new_role = await database["roles"].find_one({"_id": ObjectId(role_assign.role_id)})
        if not new_role:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role ID"
            )

        # Update user role
        result = await database["users"].find_one_and_update(
            {"_id": ObjectId(user_id)},
            {"$set": {"role_id": role_assign.role_id, "updatedAt": datetime.utcnow()}},
            return_document=True,
        )

        return UserResponse(
            _id=str(result["_id"]),
            username=result["username"],
            email=result["email"],
            name=result.get("name"),
            role_id=result["role_id"],
            role_name=new_role.get("name", "Unknown"),
            is_active=result.get("is_active", True),
            created_at=result["createdAt"],
            updated_at=result["updatedAt"],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error assigning role: {str(e)}"
        )


@router.put("/{user_id}/activate", response_model=UserResponse)
async def activate_user(
    user_id: str,
    current_user: dict = Depends(require_resource_permission("users", "manage"))
):
    """Activate a user account (Requires users/manage permission)"""
    try:
        # 🚨 FIX: Initialize database connection
        database = get_database()
        
        result = await database["users"].find_one_and_update(
            {"_id": ObjectId(user_id)},
            {"$set": {"is_active": True, "updatedAt": datetime.utcnow()}},
            return_document=True,
        )

        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        role = await database["roles"].find_one({"_id": ObjectId(result["role_id"])})

        return UserResponse(
            _id=str(result["_id"]),
            username=result["username"],
            email=result["email"],
            name=result.get("name"),
            role_id=result["role_id"],
            role_name=role.get("name") if role else "Unknown",
            is_active=result.get("is_active", True),
            created_at=result["createdAt"],
            updated_at=result["updatedAt"],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error activating user: {str(e)}"
        )


@router.put("/{user_id}/deactivate", response_model=UserResponse)
async def deactivate_user(
    user_id: str,
    current_user: dict = Depends(require_resource_permission("users", "manage"))
):
    """Deactivate a user account (Requires users/manage permission)"""
    try:
        # 🚨 FIX: Initialize database connection
        database = get_database()
        
        result = await database["users"].find_one_and_update(
            {"_id": ObjectId(user_id)},
            {"$set": {"is_active": False, "updatedAt": datetime.utcnow()}},
            return_document=True,
        )

        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        role = await database["roles"].find_one({"_id": ObjectId(result["role_id"])})

        return UserResponse(
            _id=str(result["_id"]),
            username=result["username"],
            email=result["email"],
            name=result.get("name"),
            role_id=result["role_id"],
            role_name=role.get("name") if role else "Unknown",
            is_active=result.get("is_active", True),
            created_at=result["createdAt"],
            updated_at=result["updatedAt"],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deactivating user: {str(e)}"
        )