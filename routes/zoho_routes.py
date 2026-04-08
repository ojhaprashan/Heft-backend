"""
Zoho API Routes
Endpoints for Zoho integration
"""
from fastapi import APIRouter, HTTPException
from controllers.zoho_controller import ZohoController
import traceback

router = APIRouter(prefix="/api/zoho", tags=["zoho"])
controller = ZohoController()


@router.get("/items/new")
async def get_new_items():
    """
    Fetch new items from Zoho that are not in database
    
    Returns:
        - success: Boolean indicating success
        - data: List of new items from Zoho
        - count: Number of new items
        - error: Error message if failed
    """
    try:
        print("[INFO] GET /api/zoho/items/new endpoint called")
        result = await controller.get_new_items()
        
        if result["success"]:
            print(f"[SUCCESS] Returning {result.get('count', 0)} items")
            return result
        else:
            error_msg = result.get("error", "Unknown error")
            print(f"[ERROR] Controller returned error: {error_msg}")
            raise HTTPException(status_code=400, detail=error_msg)
            
    except HTTPException:
        raise  # Re-raise HTTP exceptions
    except Exception as e:
        error_msg = f"Unexpected error in get_new_items endpoint: {str(e)}"
        print(f"[ERROR] {error_msg}")
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=error_msg)


@router.post("/exchange-token")
async def exchange_token(payload: dict):
    """
    Exchange authorization code for access token
    
    Body:
        - code: Authorization code from Zoho
        - state: State parameter for CSRF protection
    """
    try:
        result = await controller.exchange_token(
            payload.get("code"),
            payload.get("state")
        )
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["error"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/customers")
async def get_customers():
    """
    Fetch all customers from Zoho Books API
    
    Returns:
        - success: Boolean indicating success
        - data: List of customers with id, name, companyName, email
        - count: Number of customers fetched
        - error: Error message if failed
    """
    try:
        print("[INFO] GET /api/zoho/customers endpoint called")
        result = await controller.get_customers()
        
        if result["success"]:
            print(f"[SUCCESS] Returning {result.get('count', 0)} customers")
            return result
        else:
            error_msg = result.get("error", "Unknown error")
            print(f"[ERROR] Controller returned error: {error_msg}")
            raise HTTPException(status_code=400, detail=error_msg)
            
    except HTTPException:
        raise  # Re-raise HTTP exceptions
    except Exception as e:
        error_msg = f"Unexpected error in get_customers endpoint: {str(e)}"
        print(f"[ERROR] {error_msg}")
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=error_msg)
