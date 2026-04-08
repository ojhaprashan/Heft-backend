"""
RBAC Service Layer
Handles Role, Permission, and User-Role-Permission business logic
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from bson.objectid import ObjectId
from database.connection import get_database
from models.rbac_model import (
    PermissionCreate, RoleCreate, RoleUpdate, RolePermissionAssign,
    PermissionResponse, RoleResponse, RoleSimpleResponse, UserDetailResponse,
    UserMenusResponse, MenuItem, MenuPermission
)

# 🚨 FIX: Bulletproof ID Query Builder
def _build_id_query(doc_id: str) -> dict:
    """
    Safely queries the database regardless of how the ID was originally saved.
    Catches:
    1. Standard MongoDB ObjectIds
    2. Custom String _ids
    3. Explicit 'id' fields (Very common in manually seeded JSON data)
    """
    conditions = [
        {"_id": doc_id},
        {"id": doc_id}  # Catch the field if it was seeded as a string named "id"
    ]
    
    if ObjectId.is_valid(doc_id):
        conditions.append({"_id": ObjectId(doc_id)})
        
    return {"$or": conditions}


class PermissionService:
    """Service for managing permissions"""

    COLLECTION_NAME = "permissions"

    @classmethod
    async def create_permission(cls, permission_data: PermissionCreate) -> PermissionResponse:
        """Create a new permission"""
        database = get_database()
        permission_doc = {
            "name": permission_data.name,
            "description": permission_data.description,
            "resource": permission_data.resource,
            "action": permission_data.action,
            "menu_path": permission_data.menu_path,
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
        }

        result = await database[cls.COLLECTION_NAME].insert_one(permission_doc)
        permission_doc["_id"] = str(result.inserted_id)
        return PermissionResponse(**permission_doc)

    @classmethod
    async def get_permission_by_id(cls, permission_id: str) -> Optional[Dict]:
        """Get permission by ID"""
        try:
            database = get_database()
            return await database[cls.COLLECTION_NAME].find_one(_build_id_query(permission_id))
        except Exception:
            return None

    @classmethod
    async def get_all_permissions(cls, skip: int = 0, limit: int = 100) -> List[Dict]:
        """Get all permissions with pagination"""
        database = get_database()
        cursor = database[cls.COLLECTION_NAME].find().skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    @classmethod
    async def get_permissions_by_ids(cls, permission_ids: List[str]) -> List[Dict]:
        """Get multiple permissions by IDs"""
        try:
            database = get_database()
            
            # Safely build a list of both strings and ObjectIds to match however they are stored
            query_ids = []
            for pid in permission_ids:
                query_ids.append(pid)
                if ObjectId.is_valid(pid):
                    query_ids.append(ObjectId(pid))
                    
            cursor = database[cls.COLLECTION_NAME].find({"_id": {"$in": query_ids}})
            return await cursor.to_list(length=None)
        except Exception:
            return []

    @classmethod
    async def delete_permission(cls, permission_id: str) -> bool:
        """Delete a permission and clean up from roles"""
        try:
            database = get_database()
            result = await database[cls.COLLECTION_NAME].delete_one(_build_id_query(permission_id))
            
            if result.deleted_count > 0:
                # 🚨 CRITICAL FIX: Pull this permission from any role that currently has it assigned
                await database["roles"].update_many(
                    {},
                    {"$pull": {"permission_ids": str(permission_id)}}
                )
                return True
                
            return False
        except Exception as e:
            print(f"Error deleting permission: {e}")
            return False

    @classmethod
    async def permission_exists(cls, permission_id: str) -> bool:
        """Check if permission exists"""
        try:
            database = get_database()
            return await database[cls.COLLECTION_NAME].find_one(_build_id_query(permission_id)) is not None
        except Exception:
            return False


class RoleService:
    """Service for managing roles"""

    COLLECTION_NAME = "roles"

    @classmethod
    async def create_role(cls, role_data: RoleCreate, is_builtin: bool = False) -> RoleResponse:
        """Create a new role"""
        database = get_database()
        role_doc = {
            "name": role_data.name,
            "description": role_data.description,
            "is_builtin": is_builtin,
            "permission_ids": role_data.permission_ids or [],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
        }

        result = await database[cls.COLLECTION_NAME].insert_one(role_doc)
        role_doc["_id"] = result.inserted_id

        permissions = []
        if role_doc["permission_ids"]:
            permissions = await PermissionService.get_permissions_by_ids(role_doc["permission_ids"])

        return cls._format_role_response(role_doc, permissions)

    @classmethod
    async def get_role_by_id(cls, role_id: str) -> Optional[RoleResponse]:
        """Get role by ID with permissions"""
        try:
            database = get_database()
            role_doc = await database[cls.COLLECTION_NAME].find_one(_build_id_query(role_id))
            if not role_doc:
                return None

            permissions = []
            if role_doc.get("permission_ids"):
                permissions = await PermissionService.get_permissions_by_ids(role_doc["permission_ids"])

            return cls._format_role_response(role_doc, permissions)
        except Exception:
            return None

    @classmethod
    async def get_role_by_name(cls, role_name: str) -> Optional[Dict]:
        """Get role by name (case-insensitive)"""
        database = get_database()
        return await database[cls.COLLECTION_NAME].find_one(
            {"name": {"$regex": f"^{role_name}$", "$options": "i"}}
        )

    @classmethod
    async def get_all_roles(cls, skip: int = 0, limit: int = 100) -> List[RoleResponse]:
        """Get all roles"""
        database = get_database()
        cursor = database[cls.COLLECTION_NAME].find().skip(skip).limit(limit)
        roles = await cursor.to_list(length=limit)

        result = []
        for role_doc in roles:
            permissions = []
            if role_doc.get("permission_ids"):
                permissions = await PermissionService.get_permissions_by_ids(role_doc["permission_ids"])
            result.append(cls._format_role_response(role_doc, permissions))

        return result

    @classmethod
    async def update_role(cls, role_id: str, role_data: RoleUpdate) -> Optional[RoleResponse]:
        """Update a role"""
        try:
            database = get_database()
            update_doc = {"updatedAt": datetime.utcnow()}
            if role_data.name:
                update_doc["name"] = role_data.name
            if role_data.description is not None:
                update_doc["description"] = role_data.description

            result = await database[cls.COLLECTION_NAME].find_one_and_update(
                _build_id_query(role_id),
                {"$set": update_doc},
                return_document=True,
            )
            if not result:
                return None

            permissions = []
            if result.get("permission_ids"):
                permissions = await PermissionService.get_permissions_by_ids(result["permission_ids"])

            return cls._format_role_response(result, permissions)
        except Exception:
            return None

    @classmethod
    async def assign_permissions_to_role(
        cls, role_id: str, permission_assign: RolePermissionAssign
    ) -> Optional[RoleResponse]:
        """Assign or update permissions for a role"""
        try:
            database = get_database()
            valid_permissions = await PermissionService.get_permissions_by_ids(
                permission_assign.permission_ids
            )
            valid_ids = [str(p["_id"]) for p in valid_permissions]

            result = await database[cls.COLLECTION_NAME].find_one_and_update(
                _build_id_query(role_id),
                {
                    "$set": {
                        "permission_ids": valid_ids,
                        "updatedAt": datetime.utcnow(),
                    }
                },
                return_document=True,
            )
            if not result:
                return None

            return cls._format_role_response(result, valid_permissions)
        except Exception:
            return None

    @classmethod
    async def delete_role(cls, role_id: str) -> bool:
        """Delete a role (only non-built-in roles)"""
        try:
            database = get_database()
            
            role = await database[cls.COLLECTION_NAME].find_one(_build_id_query(role_id))
            if not role or role.get("is_builtin", False):
                return False

            result = await database[cls.COLLECTION_NAME].delete_one(_build_id_query(role_id))
            return result.deleted_count > 0
        except Exception:
            return False

    @classmethod
    async def role_exists(cls, role_id: str) -> bool:
        """Check if role exists"""
        try:
            database = get_database()
            return await database[cls.COLLECTION_NAME].find_one(_build_id_query(role_id)) is not None
        except Exception:
            return False

    @classmethod
    def _format_role_response(cls, role_doc: Dict, permissions: List[Dict]) -> RoleResponse:
        """Format role document to response model"""
        permission_responses = [PermissionResponse(**{**p, "_id": str(p["_id"])}) for p in permissions]
        return RoleResponse(
            _id=str(role_doc["_id"]),
            name=role_doc["name"],
            description=role_doc.get("description"),
            is_builtin=role_doc.get("is_builtin", False),
            permission_ids=[str(p["_id"]) for p in permissions],
            permissions=permission_responses,
            createdAt=role_doc["createdAt"],
            updatedAt=role_doc["updatedAt"],
        )


class RBACService:
    """Service for RBAC operations (permission checking, menu generation, etc.)"""

    @classmethod
    async def get_user_permissions(cls, role_id: str) -> List[str]:
        """Get list of permission names for a role"""
        try:
            database = get_database()
            role = await database["roles"].find_one(_build_id_query(role_id))
            if not role:
                return []

            permission_ids = role.get("permission_ids", [])
            if not permission_ids:
                return []

            permissions = await PermissionService.get_permissions_by_ids(permission_ids)
            return [p["name"] for p in permissions]
        except Exception:
            return []

    @classmethod
    async def check_permission(cls, role_id: str, required_permission: str) -> bool:
        """Check if a role has a specific permission"""
        try:
            database = get_database()
            role = await database["roles"].find_one(_build_id_query(role_id))
            if not role:
                return False

            # Superadmin always has all permissions
            if role.get("name", "").lower() == "superadmin":
                return True

            permission_ids = role.get("permission_ids", [])
            if not permission_ids:
                return False

            permissions = await PermissionService.get_permissions_by_ids(permission_ids)
            for permission in permissions:
                if permission["name"] == required_permission:
                    return True

            return False
        except Exception:
            return False

    @classmethod
    async def get_user_menus(cls, role_id: str) -> UserMenusResponse:
        """Generate accessible menus and permissions for a user based on their role"""
        try:
            database = get_database()
            role = await database["roles"].find_one(_build_id_query(role_id))
            if not role:
                return UserMenusResponse()

            permission_ids = role.get("permission_ids", [])
            if not permission_ids:
                return UserMenusResponse()

            permissions = await PermissionService.get_permissions_by_ids(permission_ids)

            menu_map: Dict[str, List[Dict]] = {}
            permission_names = []

            for perm in permissions:
                permission_names.append(perm["name"])
                menu_path = perm.get("menu_path")
                if menu_path:
                    if menu_path not in menu_map:
                        menu_map[menu_path] = []
                    menu_map[menu_path].append(perm)

            menus = cls._build_menu_hierarchy(menu_map, permissions)
            return UserMenusResponse(menus=menus, permissions=permission_names)
        except Exception:
            return UserMenusResponse()

    @classmethod
    def _build_menu_hierarchy(
        cls, menu_map: Dict[str, List[Dict]], permissions: List[Dict]
    ) -> List[MenuItem]:
        """Build hierarchical menu structure from flat menu paths"""
        menu_tree: Dict[str, MenuItem] = {}

        for path, perms in menu_map.items():
            if not path:
                continue

            parts = path.strip("/").split("/")
            current_path = ""

            for i, part in enumerate(parts):
                current_path = f"{current_path}/{part}" if current_path else f"/{part}"

                if current_path not in menu_tree:
                    label = part.replace("_", " ").replace("-", " ").title()

                    menu_perms = []
                    if i == len(parts) - 1:
                        menu_perms = [
                            MenuPermission(
                                permission_id=str(p["_id"]),
                                permission_name=p["name"],
                                resource=p.get("resource", ""),
                                action=p.get("action", ""),
                            )
                            for p in perms
                        ]

                    menu_tree[current_path] = MenuItem(
                        path=current_path,
                        label=label,
                        permissions=menu_perms,
                    )

        root_menus = []
        for path, item in sorted(menu_tree.items()):
            parts = path.strip("/").split("/")
            if len(parts) == 1:
                root_menus.append(item)

        return root_menus

    @classmethod
    async def get_user_with_permissions(cls, user_id: str) -> Optional[UserDetailResponse]:
        """Get user with their role and permissions"""
        try:
            database = get_database()

            user = await database["users"].find_one(_build_id_query(user_id))
            if not user:
                return None

            role_id = user.get("role_id")
            role = await database["roles"].find_one(_build_id_query(role_id)) if role_id else None

            permissions = []
            if role and role.get("permission_ids"):
                permissions = await PermissionService.get_permissions_by_ids(
                    role["permission_ids"]
                )

            return UserDetailResponse(
                _id=str(user["_id"]),
                username=user["username"],
                email=user["email"],
                name=user.get("name"),
                role_id=str(role["_id"]) if role else "",
                role_name=role.get("name") if role else None,
                is_active=user.get("is_active", True),
                role=RoleSimpleResponse(
                    _id=str(role["_id"]),
                    name=role["name"],
                    description=role.get("description"),
                    is_builtin=role.get("is_builtin", False),
                    permission_ids=[str(p["_id"]) for p in permissions],
                    createdAt=role["createdAt"],
                    updatedAt=role["updatedAt"],
                ) if role else None,
                permissions=[PermissionResponse(**{**p, "_id": str(p["_id"])}) for p in permissions],
                created_at=user["createdAt"],
                updated_at=user["updatedAt"],
            )
        except Exception:
            return None