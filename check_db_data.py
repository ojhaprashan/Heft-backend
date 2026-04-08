"""Check existing users in database"""
import asyncio
from database.connection import connect_to_mongo, close_mongo_connection, get_database

async def check_users():
    await connect_to_mongo()
    db = get_database()
    
    print("Users in database:")
    users = await db["users"].find().to_list(length=None)
    for user in users:
        print(f"  - Username: {user.get('username')}, Role: {user.get('role')}, Role ID: {user.get('role_id')}")
    
    print("\nRoles in database:")
    roles = await db["roles"].find().to_list(length=None)
    for role in roles:
        print(f"  - Role: {role.get('name')}, Permissions: {role.get('permission_ids', [])}")
    
    print("\nPermissions in database:")
    perms = await db["permissions"].find().to_list(length=None)
    for perm in perms:
        print(f"  - {perm.get('name')}: {perm.get('resource')} / {perm.get('action')}")
    
    await close_mongo_connection()

asyncio.run(check_users())
