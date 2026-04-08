"""
Verify comprehensive permissions are seeded correctly
Run this to check that all permissions exist in the database
"""
import asyncio
from database.connection import connect_to_mongo, close_mongo_connection, get_database
from datetime import datetime

async def verify_permissions():
    """Verify all permissions are properly seeded"""
    print("\n" + "="*70)
    print("PERMISSIONS VERIFICATION")
    print("="*70)
    
    await connect_to_mongo()
    db = get_database()
    
    try:
        # Fetch all permissions
        permissions = await db["permissions"].find().to_list(length=None)
        
        print(f"\nTotal Permissions: {len(permissions)}")
        print("\nPermissions by Resource:")
        print("-" * 70)
        
        # Group by resource
        by_resource = {}
        for perm in permissions:
            resource = perm.get("resource", "unknown")
            if resource not in by_resource:
                by_resource[resource] = []
            by_resource[resource].append(perm)
        
        # Display grouped
        for resource in sorted(by_resource.keys()):
            perms = by_resource[resource]
            print(f"\n{resource.upper()} ({len(perms)} permissions):")
            for perm in sorted(perms, key=lambda p: p.get("action", "")):
                print(f"  - {perm['name']:30s} | action: {perm['action']:10s} | {perm.get('description', 'N/A')}")
        
        # Verify coverage
        print("\n" + "-"*70)
        print("RESOURCE COVERAGE:")
        print("-"*70)
        
        expected_resources = [
            "dashboard",
            "customers", 
            "quotations",
            "inventory",
            "users",
            "roles",
            "permissions",
            "zoho_import"
        ]
        
        for resource in expected_resources:
            if resource in by_resource:
                print(f"✓ {resource:20s} - {len(by_resource[resource])} permissions")
            else:
                print(f"✗ {resource:20s} - NO PERMISSIONS FOUND")
        
        # Verify system flag
        print("\n" + "-"*70)
        print("SYSTEM FLAG STATUS:")
        print("-"*70)
        
        system_perms = [p for p in permissions if p.get("is_system")]
        print(f"System permissions (non-deletable): {len(system_perms)}/{len(permissions)}")
        
        # Fetch and display role assignments
        print("\n" + "-"*70)
        print("ROLE ASSIGNMENTS:")
        print("-"*70)
        
        roles = await db["roles"].find().to_list(length=None)
        for role in sorted(roles, key=lambda r: r.get("name", "")):
            perm_count = len(role.get("permission_ids", []))
            print(f"\n{role['name'].upper()}:")
            print(f"  Assigned Permissions: {perm_count}")
            if perm_count > 0:
                # Show sample permissions
                role_perms = []
                for perm_id in role.get("permission_ids", [])[:5]:
                    perm = next((p for p in permissions if str(p["_id"]) == str(perm_id)), None)
                    if perm:
                        role_perms.append(f"    - {perm['name']}")
                for p in sorted(role_perms):
                    print(p)
                if len(role.get("permission_ids", [])) > 5:
                    print(f"    ... and {len(role.get('permission_ids', [])) - 5} more")
        
        print("\n" + "="*70)
        print("VERIFICATION COMPLETE")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await close_mongo_connection()

if __name__ == "__main__":
    asyncio.run(verify_permissions())
