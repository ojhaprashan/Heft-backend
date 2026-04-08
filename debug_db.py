import asyncio
from database.connection import connect_to_mongo, get_database

async def test():
    # Initialize database first
    await connect_to_mongo()
    
    db = get_database()
    
    try:
        # Check users collection
        users = []
        async for user in db["users"].find({}):
            print(f"User: {user['username']}, has role_id: {'role_id' in user}, role_id value: {user.get('role_id')}")
            users.append(user)
        
        print(f"\nTotal users: {len(users)}")
        
        # Check roles collection
        roles = []
        async for role in db["roles"].find({}):
            print(f"Role: {role.get('name')}")
            roles.append(role)
        
        print(f"Total roles: {len(roles)}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
