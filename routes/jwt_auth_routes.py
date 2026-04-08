"""
JWT Authentication Routes - User login/registration endpoints
"""
from fastapi import APIRouter, HTTPException, status, Depends, Header
from models.auth_model import UserLogin, TokenResponse
from models.rbac_model import UserMenusResponse
from controllers.user_controller import UserController
from dependencies.rbac_dependencies import get_current_user_profile
from services.rbac_service import RBACService
from utils.jwt_manager import JWTManager
import traceback

router = APIRouter(prefix="/api/auth", tags=["authentication"])
user_controller = UserController()


def verify_token(authorization: str = Header(None)) -> str:
    """
    Dependency to verify JWT token from Authorization header
    
    Args:
        authorization: Authorization header value (Bearer <token>)
        
    Returns:
        User ID from token
        
    Raises:
        HTTPException: If token is invalid or missing
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing"
        )

    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid authorization scheme")
        
        payload = JWTManager.verify_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise ValueError("Invalid token payload")
        
        return user_id
    except Exception as e:
        print(f"[ERROR] Token verification failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )


@router.post("/login", response_model=TokenResponse)
async def login(login_data: UserLogin):
    """
    User login endpoint
    - Authenticates existing users only
    - Validates both username and password
    - Returns JWT token on successful authentication
    
    Args:
        login_data: Login credentials (username and password)
        
    Returns:
        TokenResponse with JWT token and user information
        
    Raises:
        HTTPException: If authentication fails (invalid username or password)
    """
    print(f"[INFO] Login attempt for user: {login_data.username}")
    try:
        token_response = await user_controller.login_or_register(login_data)
        print(f"[SUCCESS] User '{login_data.username}' authenticated successfully")
        return token_response
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Login error: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/me")
async def get_current_user(user_id: str = Depends(verify_token)):
    """
    Get current authenticated user information
    
    Args:
        user_id: User ID from JWT token (injected by verify_token dependency)
        
    Returns:
        UserResponse with user information
        
    Raises:
        HTTPException: If user not found
    """
    try:
        user = await user_controller.get_current_user(user_id)
        return user
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Error fetching current user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/verify-token")
async def verify_jwt_token(authorization: str = Header(None)):
    """
    Verify JWT token validity
    
    Args:
        authorization: Authorization header with token
        
    Returns:
        Object with token validity status
        
    Raises:
        HTTPException: If token is invalid
    """
    try:
        if not authorization:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="No token provided"
            )
        
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization scheme"
            )
        
        payload = JWTManager.verify_token(token)
        return {
            "valid": True,
            "user_id": payload.get("sub"),
            "username": payload.get("username"),
            "role": payload.get("role")
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Token verification error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )


@router.get("/me/menus", response_model=UserMenusResponse)
async def get_user_menus(user_profile = Depends(get_current_user_profile)):
    """
    Get authenticated user's accessible menus and permissions
    
    Returns:
        UserMenusResponse with hierarchical menu structure and permission names
        that the user is allowed to access
    """
    try:
        menus_response = await RBACService.get_user_menus(user_profile.role_id)
        return menus_response
    except Exception as e:
        print(f"[ERROR] Error fetching user menus: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error fetching user menus"
        )
