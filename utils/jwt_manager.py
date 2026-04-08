"""
JWT Token Management Utility
Handles JWT token creation and verification
"""
from datetime import datetime, timedelta
from typing import Optional
import jwt
from os import getenv
from dotenv import load_dotenv

load_dotenv()

# JWT Configuration
JWT_SECRET = getenv("JWT_SECRET", "your-secret-key-change-in-production")
JWT_ALGORITHM = getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRATION_HOURS = int(getenv("JWT_EXPIRATION_HOURS", "24"))


class JWTManager:
    """Utility class for managing JWT tokens"""

    @staticmethod
    def create_access_token(
        user_id: str, username: str, role: str = "user", role_id: str = None, 
        email: str = None, expires_delta: Optional[timedelta] = None
    ) -> tuple[str, datetime]:
        """
        Create a JWT access token
        
        Args:
            user_id: MongoDB user ID
            username: Username
            role: User role name (e.g., "superadmin", "manager", "user")
            role_id: MongoDB role document ID
            email: User email
            expires_delta: Custom expiration time
            
        Returns:
            Tuple of (token, expiration_datetime)
        """
        if expires_delta is None:
            expires_delta = timedelta(hours=JWT_EXPIRATION_HOURS)
        
        expire = datetime.utcnow() + expires_delta
        
        payload = {
            "sub": str(user_id),
            "username": username,
            "email": email,
            "role_name": role,
            "role_id": str(role_id) if role_id else None,
            "exp": expire,
            "iat": datetime.utcnow(),
        }
        
        token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
        return token, expire

    @staticmethod
    def verify_token(token: str) -> dict:
        """
        Verify JWT token and return payload
        
        Args:
            token: JWT token string
            
        Returns:
            Token payload dictionary
            
        Raises:
            jwt.InvalidTokenError: If token is invalid or expired
        """
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            raise jwt.InvalidTokenError("Token has expired")
        except jwt.InvalidTokenError:
            raise jwt.InvalidTokenError("Invalid token")

    @staticmethod
    def get_user_id_from_token(token: str) -> str:
        """Extract user ID from token"""
        payload = JWTManager.verify_token(token)
        return payload.get("sub")

    @staticmethod
    def get_expiration_hours() -> int:
        """Get token expiration time in hours"""
        return JWT_EXPIRATION_HOURS
