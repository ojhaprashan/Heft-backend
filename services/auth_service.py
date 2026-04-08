"""
Authentication Service
Handles user management, password hashing, and authentication logic
"""
from passlib.context import CryptContext
from bson.objectid import ObjectId
from datetime import datetime
from database.connection import get_database
from models.auth_model import UserCreate, UserLogin, UserResponse, TokenResponse
from utils.jwt_manager import JWTManager
import traceback

# Password hashing configuration
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """Service class for authentication operations"""

    def __init__(self):
        """Initialize auth service with database"""
        self.db = None

    async def init_db(self):
        """Initialize database connection"""
        self.db = get_database()

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash a password using bcrypt
        
        Args:
            password: Plain text password
            
        Returns:
            Hashed password
        """
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        Verify a plain password against a hashed password
        
        Args:
            plain_password: Plain text password
            hashed_password: Hashed password from database
            
        Returns:
            True if password matches, False otherwise
        """
        return pwd_context.verify(plain_password, hashed_password)

    async def register_user(self, user_data: UserCreate) -> UserResponse:
        """
        Register a new user (direct registration only)
        
        Args:
            user_data: User registration data
            
        Returns:
            UserResponse with newly created user
        """
        if self.db is None:
            await self.init_db()

        # Check if user already exists
        existing_user = await self.db["users"].find_one({"username": user_data.username})
        if existing_user:
            raise ValueError(f"User with username '{user_data.username}' already exists")

        # Hash password
        hashed_password = self.hash_password(user_data.password)

        # Create user document
        user_doc = {
            "username": user_data.username,
            "email": user_data.email,
            "password": hashed_password,
            "name": user_data.username,  # Default name to username
            "role": "user",
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
        }

        # Insert into database
        result = await self.db["users"].insert_one(user_doc)
        user_doc["_id"] = result.inserted_id

        return self._format_user_response(user_doc, role_info=None, role_name="user", role_id=None)

    async def authenticate_user(self, login_data: UserLogin) -> TokenResponse:
        """
        Authenticate user and return JWT token
        Validates that user exists and password matches
        
        Args:
            login_data: Login credentials (username/email and password)
            
        Returns:
            TokenResponse with JWT token and user information including permissions
        """
        if self.db is None:
            await self.init_db()

        try:
            # Try to find existing user
            user = await self.db["users"].find_one({"username": login_data.username})

            # User must exist - no auto-registration
            if not user:
                print(f"[WARNING] Login attempt with non-existent username: '{login_data.username}'")
                raise ValueError("Invalid username or password")

            # Verify password
            if not self.verify_password(login_data.password, user["password"]):
                print(f"[WARNING] Invalid password attempt for user: '{login_data.username}'")
                raise ValueError("Invalid username or password")

            # Get user's role information
            role_id = user.get("role_id")
            role_name = "user"  # default
            role_info = None
            permissions = []
            
            if role_id:
                try:
                    role = await self.db["roles"].find_one({"_id": ObjectId(role_id)})
                    if role:
                        role_name = role.get("name", "user")
                        # Convert permission_ids to strings for Pydantic validation
                        permission_ids_raw = role.get("permission_ids", [])
                        permission_ids_str = [str(pid) if not isinstance(pid, str) else pid for pid in permission_ids_raw]
                        
                        # Build role info object with permissions
                        role_info = {
                            "_id": str(role["_id"]),
                            "name": role.get("name"),
                            "description": role.get("description"),
                            "permission_ids": permission_ids_str
                        }
                        
                        # Fetch actual permissions for this role
                        if permission_ids_raw:
                            try:
                                permissions = await self._fetch_permissions_by_ids(permission_ids_raw)
                            except Exception as e:
                                print(f"[WARNING] Could not fetch permissions: {str(e)}")
                                permissions = []
                except Exception as e:
                    print(f"[WARNING] Could not fetch role details: {str(e)}")

            # Generate JWT token with role_id
            token, expires_at = JWTManager.create_access_token(
                user_id=str(user["_id"]),
                username=user["username"],
                role=role_name,
                role_id=role_id,
                email=user.get("email")
            )

            user_response = self._format_user_response(user, role_info=role_info, role_name=role_name, role_id=role_id, permissions=permissions)

            return TokenResponse(
                access_token=token,
                token_type="bearer",
                user=user_response,
                expires_in=JWTManager.get_expiration_hours() * 3600
            )

        except Exception as e:
            print(f"[ERROR] Authentication error: {str(e)}")
            print(traceback.format_exc())
            raise ValueError("Invalid username or password")

    async def get_user_by_id(self, user_id: str) -> UserResponse:
        """
        Get user by ID
        
        Args:
            user_id: User MongoDB ID
            
        Returns:
            UserResponse with user information and permissions
        """
        if self.db is None:
            await self.init_db()

        user = await self.db["users"].find_one({"_id": ObjectId(user_id)})
        if not user:
            raise ValueError(f"User with ID '{user_id}' not found")

        # Fetch role information if role_id exists
        role_id = user.get("role_id")
        role_info = None
        role_name = None
        permissions = []
        
        if role_id:
            try:
                role = await self.db["roles"].find_one({"_id": ObjectId(role_id)})
                if role:
                    role_name = role.get("name")
                    # Convert permission_ids to strings for Pydantic validation
                    permission_ids_raw = role.get("permission_ids", [])
                    permission_ids_str = [str(pid) if not isinstance(pid, str) else pid for pid in permission_ids_raw]
                    
                    role_info = {
                        "_id": str(role["_id"]),
                        "name": role.get("name"),
                        "description": role.get("description"),
                        "permission_ids": permission_ids_str
                    }
                    
                    # Fetch actual permissions for this role
                    if permission_ids_raw:
                        try:
                            permissions = await self._fetch_permissions_by_ids(permission_ids_raw)
                        except Exception as e:
                            print(f"[WARNING] Could not fetch permissions: {str(e)}")
                            permissions = []
            except Exception as e:
                print(f"[WARNING] Could not fetch role for user {user_id}: {str(e)}")

        return self._format_user_response(user, role_info=role_info, role_name=role_name, role_id=role_id, permissions=permissions)

    async def _fetch_permissions_by_ids(self, permission_ids: list) -> list:
        """
        Fetch permission documents from database by their IDs
        Converts ObjectId to string for Pydantic validation
        
        Args:
            permission_ids: List of permission IDs to fetch
            
        Returns:
            List of permission documents with _id, name, resource, action, description
        """
        if self.db is None:
            await self.init_db()
        
        if not permission_ids:
            return []
        
        try:
            object_ids = [ObjectId(pid) if isinstance(pid, str) else pid for pid in permission_ids]
            permissions = await self.db["permissions"].find(
                {"_id": {"$in": object_ids}}
            ).to_list(length=None)
            
            # Convert ObjectId to string for Pydantic validation
            for perm in permissions:
                perm["_id"] = str(perm["_id"])
            
            return permissions
        except Exception as e:
            print(f"[WARNING] Failed to fetch permissions: {str(e)}")
            return []
    
    @staticmethod
    def _is_valid_object_id(oid: str) -> bool:
        """Check if string is a valid MongoDB ObjectId"""
        try:
            ObjectId(oid)
            return True
        except:
            return False

    @staticmethod
    def _format_user_response(user: dict, role_info: dict = None, role_name: str = None, role_id: str = None, permissions: list = None) -> UserResponse:
        """Format user document as UserResponse (without password)"""
        from models.auth_model import UserResponse, RoleInfo, PermissionInfo
        
        # Build role object if role_info is provided
        role_obj = None
        if role_info:
            try:
                role_obj = RoleInfo(**role_info)
            except Exception as e:
                print(f"[WARNING] Could not create RoleInfo: {str(e)}")
        
        # Build permission objects if permissions are provided
        permission_objs = []
        if permissions:
            for perm in permissions:
                try:
                    permission_objs.append(PermissionInfo(**perm))
                except Exception as e:
                    print(f"[WARNING] Could not create PermissionInfo: {str(e)}")
        
        return UserResponse(
            id=str(user["_id"]),
            username=user["username"],
            email=user.get("email"),
            name=user.get("name", user["username"]),
            role=role_obj,
            role_id=role_id or user.get("role_id"),
            role_name=role_name or user.get("role_name"),
            permissions=permission_objs,
            createdAt=user.get("createdAt", datetime.utcnow()),
            updatedAt=user.get("updatedAt", datetime.utcnow()),
        )
