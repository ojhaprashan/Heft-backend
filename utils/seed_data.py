"""
Database Seed Data - RBAC Initialization
Initializes default roles, permissions, and users on app startup
"""
from datetime import datetime
import bcrypt
from bson.objectid import ObjectId
from utils.comprehensive_permissions import get_all_permissions


async def seed_rbac_system():
    """
    Seed RBAC system with default roles and permissions
    This is called during application startup
    """
    from database.connection import get_database
    
    print("\n[INFO] [LOCK] Initializing RBAC System...")
    
    try:
        database = get_database()
        # =====================================================================
        # STEP 1: Create default permissions (Comprehensive permissions for all resources)
        # =====================================================================
        permissions_to_create = get_all_permissions()
        
        permission_map = {}  # Map of permission name to ID
        existing_permissions = await database["permissions"].find({}).to_list(None)
        existing_perm_names = {p["name"] for p in existing_permissions}
        
        for perm_data in permissions_to_create:
            if perm_data["name"] not in existing_perm_names:
                perm_doc = {
                    "name": perm_data["name"],
                    "resource": perm_data["resource"],
                    "action": perm_data["action"],
                    "description": perm_data.get("description", ""),
                    "is_system": True,  # Mark as system permission (non-deletable)
                    "createdAt": datetime.utcnow(),
                    "updatedAt": datetime.utcnow(),
                }
                result = await database["permissions"].insert_one(perm_doc)
                permission_map[perm_data["name"]] = str(result.inserted_id)
                print(f"  [OK] Permission created: {perm_data['name']}")
        
        # If some permissions already exist, fetch their IDs
        all_permissions = await database["permissions"].find({}).to_list(None)
        for perm in all_permissions:
            permission_map[perm["name"]] = str(perm["_id"])
        
        # =====================================================================
        # STEP 2: Create default roles with permissions
        # =====================================================================
        
        # Superadmin: Has ALL permissions
        superadmin_perm_ids = [perm["_id"] for perm in all_permissions]
        
        # Manager: Can manage most things except system permissions
        manager_perm_names = [
            # Dashboard
            "view_dashboard",
            # Customers
            "view_customers", "create_customer", "update_customer", "export_customers", "import_customers",
            # Quotations
            "view_quotations", "create_quotation", "update_quotation", "export_quotation",
            # Inventory
            "view_inventory", "create_inventory", "update_inventory", "export_inventory", "import_inventory",
            # Users
            "view_users", "create_user", "update_user", "assign_roles", "manage_users",
            # Roles
            "view_roles", "manage_roles",
            # Backups
            "view_backups", "manage_backups",
        ]
        manager_perm_ids = [
            perm["_id"] for perm in all_permissions
            if perm["name"] in manager_perm_names
        ]
        
        # Viewer: Can only view data (read-only access)
        viewer_perm_names = [
            "view_dashboard",
            "view_customers",
            "view_quotations",
            "view_inventory",
        ]
        viewer_perm_ids = [
            perm["_id"] for perm in all_permissions
            if perm["name"] in viewer_perm_names
        ]
        
        roles_to_create = [
            {
                "name": "superadmin",
                "description": "Super Administrator with all permissions",
                "is_builtin": True,
                "permission_ids": superadmin_perm_ids,
            },
            {
                "name": "manager",
                "description": "Manager with most operational permissions",
                "is_builtin": True,
                "permission_ids": manager_perm_ids,
            },
            {
                "name": "viewer",
                "description": "Read-only access to data",
                "is_builtin": True,
                "permission_ids": viewer_perm_ids,
            },
        ]
        
        role_map = {}  # Map of role name to ID
        existing_roles = await database["roles"].find({}).to_list(None)
        existing_role_names = {r["name"].lower() for r in existing_roles}
        
        for role_data in roles_to_create:
            if role_data["name"].lower() not in existing_role_names:
                role_doc = {
                    "name": role_data["name"],
                    "description": role_data.get("description", ""),
                    "is_builtin": role_data.get("is_builtin", False),
                    "permission_ids": role_data["permission_ids"],
                    "createdAt": datetime.utcnow(),
                    "updatedAt": datetime.utcnow(),
                }
                result = await database["roles"].insert_one(role_doc)
                role_map[role_data["name"]] = str(result.inserted_id)
                print(f"  [OK] Role created: {role_data['name']} with {len(role_data['permission_ids'])} permissions")
        
        # If roles already exist, fetch their IDs
        all_roles = await database["roles"].find({}).to_list(None)
        for role in all_roles:
            role_map[role["name"]] = str(role["_id"])
        
        # =====================================================================
        # STEP 3: Create superadmin user if no users exist
        # =====================================================================
        users_count = await database["users"].count_documents({})
        
        if users_count == 0:
            superadmin_role = next((r for r in all_roles if r["name"].lower() == "superadmin"), None)
            
            if superadmin_role:
                password_hash = bcrypt.hashpw(b"superadmin@123", bcrypt.gensalt())
                
                superadmin_user = {
                    "username": "superadmin",
                    "email": "superadmin@heft.com",
                    "password": password_hash,
                    "name": "Super Administrator",
                    "role_id": str(superadmin_role["_id"]),
                    "is_active": True,
                    "createdAt": datetime.utcnow(),
                    "updatedAt": datetime.utcnow(),
                }
                
                result = await database["users"].insert_one(superadmin_user)
                print(f"  [OK] Superadmin user created: superadmin (ID: {result.inserted_id})")
                print(f"\n" + "="*70)
                print("  🎉 RBAC SYSTEM INITIALIZED SUCCESSFULLY!")
                print("="*70)
                print(f"  Default Superadmin Credentials:")
                print(f"    Username: superadmin")
                print(f"    Password: superadmin@123")
                print(f"    [WARNING] CHANGE THIS PASSWORD IN PRODUCTION!")
                print(f"\n  Default Roles Created:")
                print(f"    • superadmin - All permissions")
                print(f"    • manager - Most operational permissions")
                print(f"    • viewer - Read-only access")
                print("="*70 + "\n")
            else:
                print("[WARNING] Could not create superadmin user - superadmin role not found")
        else:
            print(f"  [INFO] Users already exist ({users_count}). Skipping superadmin user creation.")
        
        print("[SUCCESS] [OK] RBAC System initialization completed!")
        
    except Exception as e:
        print(f"[ERROR] Error during RBAC seeding: {str(e)}")
        import traceback
        traceback.print_exc()


async def seed_initial_users():
    """
    Legacy function - now calls seed_rbac_system
    Kept for backward compatibility
    """
    await seed_rbac_system()
