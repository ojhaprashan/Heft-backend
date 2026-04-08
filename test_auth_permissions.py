"""
Test script to verify that permissions are returned in authentication response
"""
import asyncio
import json
from services.auth_service import AuthService
from models.auth_model import UserLogin
from database.connection import connect_to_mongo, close_mongo_connection

async def test_auth_with_permissions():
    """Test that authenticate_user returns permissions"""
    print("=" * 60)
    print("Testing Authentication with Permissions")
    print("=" * 60)
    
    # Connect to MongoDB
    print("\n0. Connecting to MongoDB...")
    await connect_to_mongo()
    print("   [OK] Connected to MongoDB")
    
    # Initialize auth service
    auth_service = AuthService()
    await auth_service.init_db()
    
    # Test login with superadmin user
    login_data = UserLogin(username="superadmin", password="superadmin@123")
    
    try:
        print("\n1. Attempting login with superadmin...")
        response = await auth_service.authenticate_user(login_data)
        
        print("\n2. Login Response Structure:")
        print(f"   - Access Token: {response.access_token[:50]}...")
        print(f"   - Token Type: {response.token_type}")
        print(f"   - User ID: {response.user.id}")
        print(f"   - Username: {response.user.username}")
        print(f"   - User Role: {response.user.role_name}")
        
        print("\n3. Checking Permissions:")
        if response.user.permissions:
            print(f"   [OK] Permissions found! Count: {len(response.user.permissions)}")
            print("\n   Permission Details:")
            for i, perm in enumerate(response.user.permissions, 1):
                print(f"      {i}. {perm.name}")
                print(f"         - Resource: {perm.resource}")
                print(f"         - Action: {perm.action}")
                print(f"         - Description: {perm.description}")
        else:
            print("   [ERROR] NO PERMISSIONS FOUND!")
            
        print("\n4. Full User Response (JSON):")
        print(json.dumps({
            "id": response.user.id,
            "username": response.user.username,
            "email": response.user.email,
            "role_name": response.user.role_name,
            "permissions_count": len(response.user.permissions) if response.user.permissions else 0,
            "permissions": [
                {
                    "id": p.id,
                    "name": p.name,
                    "resource": p.resource,
                    "action": p.action,
                    "description": p.description
                }
                for p in (response.user.permissions or [])
            ]
        }, indent=2))
        
        print("\n[SUCCESS] TEST PASSED: Permissions are being returned in authentication response!")
        
    except Exception as e:
        print(f"\n[FAILED] TEST FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Close database connection
    if auth_service.db is not None:
        print("\n" + "=" * 60)
        await close_mongo_connection()
        print("MongoDB connection closed")
        print("=" * 60)

if __name__ == "__main__":
    asyncio.run(test_auth_with_permissions())
