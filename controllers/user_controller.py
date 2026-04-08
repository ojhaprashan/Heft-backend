"""
User Controller - Handles user authentication endpoints
"""
from fastapi import HTTPException, status
from models.auth_model import UserLogin, UserCreate
from services.auth_service import AuthService
import traceback


class UserController:
    """Controller class for user management"""

    def __init__(self):
        """Initialize user controller"""
        self.auth_service = AuthService()

    async def login_or_register(self, login_data: UserLogin):
        """
        Authenticate user - validates existing users only
        
        Args:
            login_data: Login credentials
            
        Returns:
            TokenResponse with JWT token
            
        Raises:
            HTTPException: If authentication fails
        """
        try:
            await self.auth_service.init_db()
            token_response = await self.auth_service.authenticate_user(login_data)
            return token_response
        except ValueError as e:
            print(f"[ERROR] Login/Registration error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        except Exception as e:
            print(f"[ERROR] Unexpected error during login: {str(e)}")
            print(traceback.format_exc())
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error"
            )

    async def get_current_user(self, user_id: str):
        """
        Get current user by ID (used for token verification)
        
        Args:
            user_id: User MongoDB ID from JWT token
            
        Returns:
            UserResponse
            
        Raises:
            HTTPException: If user not found
        """
        try:
            await self.auth_service.init_db()
            user = await self.auth_service.get_user_by_id(user_id)
            return user
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        except Exception as e:
            print(f"[ERROR] Error fetching user: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error"
            )
