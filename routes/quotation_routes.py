"""
Quotation API Routes
Endpoints for quotation management
"""
from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Dict, Any
from controllers.quotation_controller import QuotationController
from models.quotation_model import QuotationCreate, QuotationUpdate
from dependencies.rbac_dependencies import require_resource_permission, get_current_user

router = APIRouter(prefix="/api/quotations", tags=["quotations"])
controller = QuotationController()


@router.post("/")
async def create_quotation(
    quotation_data: QuotationCreate,
    current_user: dict = Depends(require_resource_permission("quotations", "create"))
):
    """
    Create a new quotation (Requires quotations/create permission)
    
    Body:
        {
            "status": "draft",
            "customer": {"name": "...", "email": "..."},
            "items": [...],
            "totalPrice": 0.0,
            "createdBy": "user_id"
        }
    
    Returns:
        - success: Boolean
        - data: Created quotation with _id mapped to id
        - message: Status message
    """
    try:
        result = await controller.create_quotation(quotation_data)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["error"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
async def get_all_quotations(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: dict = Depends(require_resource_permission("quotations", "read"))
):
    """
    Get all quotations sorted by createdAt descending (Requires quotations/read permission)
    
    Query Parameters:
        - skip: Number of quotations to skip (pagination)
        - limit: Number of quotations to return
    
    Returns:
        - success: Boolean
        - data: List of quotations
        - count: Total quotations returned
    """
    try:
        result = await controller.get_all_quotations(skip=skip, limit=limit)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["error"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{quotation_id}")
async def get_quotation(
    quotation_id: str,
    current_user: dict = Depends(require_resource_permission("quotations", "read"))
):
    """
    Get a specific quotation by ID (Requires quotations/read permission)
    
    Path Parameters:
        - quotation_id: MongoDB _id of the quotation (mapped from response.id)
    
    Returns:
        - success: Boolean
        - data: Quotation object with _id mapped to id
    """
    try:
        # Validate quotation_id
        if not quotation_id or quotation_id == "undefined":
            raise HTTPException(status_code=400, detail="Invalid quotation ID")
        
        result = await controller.get_quotation(quotation_id)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=404, detail=result["error"])
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{quotation_id}")
async def update_quotation(
    quotation_id: str,
    update_data: QuotationUpdate,
    current_user: dict = Depends(require_resource_permission("quotations", "update"))
):
    """
    Update a quotation (Requires quotations/update permission)
    Completely overwrites the customer, items, totalPrice, and status fields
    
    Path Parameters:
        - quotation_id: MongoDB _id of the quotation
    
    Body:
        {
            "status": "draft",
            "customer": {...},
            "items": [...],
            "totalPrice": 100.50
        }
    
    Returns:
        - success: Boolean
        - data: Updated quotation with _id mapped to id
        - message: Status message
    """
    try:
        # Validate quotation_id
        if not quotation_id or quotation_id == "undefined":
            raise HTTPException(status_code=400, detail="Invalid quotation ID")
        
        result = await controller.update_quotation(quotation_id, update_data)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=404, detail=result["error"])
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{quotation_id}")
async def delete_quotation(
    quotation_id: str,
    current_user: dict = Depends(require_resource_permission("quotations", "delete"))
):
    """
    Delete a quotation (Requires quotations/delete permission)
    
    Path Parameters:
        - quotation_id: MongoDB _id of the quotation
    
    Returns:
        - success: Boolean
        - message: Status message
    """
    try:
        # Validate quotation_id
        if not quotation_id or quotation_id == "undefined":
            raise HTTPException(status_code=400, detail="Invalid quotation ID")
        
        result = await controller.delete_quotation(quotation_id)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=404, detail=result["error"])
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
@router.post("/{quotation_id}/zoho")
async def send_to_zoho(
    quotation_id: str,
    # Keep your permission dependency if you are using it:
    # current_user: dict = Depends(require_resource_permission("quotations", "update")) 
):
    """
    Send a saved quotation to Zoho Books as an Estimate
    """
    try:
        if not quotation_id or quotation_id == "undefined":
            raise HTTPException(status_code=400, detail="Invalid quotation ID")
        
        result = await controller.send_to_zoho(quotation_id)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["error"])
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))