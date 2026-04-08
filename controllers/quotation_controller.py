"""
Quotation Controller - Handles quotation API logic
"""
from services.quotation_service import QuotationService
from services.zoho_service import ZohoService
from models.quotation_model import QuotationCreate, QuotationUpdate
from typing import List, Dict, Any, Optional


class QuotationController:
    def __init__(self):
        self.quotation_service = QuotationService()
        self.zoho_service = ZohoService()

    async def create_quotation(self, quotation_data: QuotationCreate):
        """
        Create a new quotation
        """
        try:
            quotation = await self.quotation_service.create_quotation(quotation_data)
            return {
                "success": True,
                "data": quotation,
                "message": "Quotation created successfully"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": None,
            }

    async def get_all_quotations(self, skip: int = 0, limit: int = 100):
        """
        Get all quotations
        """
        try:
            quotations = await self.quotation_service.get_all_quotations(skip=skip, limit=limit)
            return {
                "success": True,
                "data": quotations,
                "count": len(quotations),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": [],
            }

    async def get_quotation(self, quotation_id: str):
        """
        Get a specific quotation by ID
        """
        try:
            quotation = await self.quotation_service.get_quotation_by_id(quotation_id)
            
            if not quotation:
                return {
                    "success": False,
                    "error": "Quotation not found",
                    "data": None,
                }
            
            return {
                "success": True,
                "data": quotation,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": None,
            }

    async def update_quotation(self, quotation_id: str, update_data: QuotationUpdate):
        """
        Update an existing quotation
        """
        try:
            quotation = await self.quotation_service.update_quotation(quotation_id, update_data)
            
            if not quotation:
                return {
                    "success": False,
                    "error": "Quotation not found",
                    "data": None,
                }
            
            return {
                "success": True,
                "data": quotation,
                "message": "Quotation updated successfully"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": None,
            }

    async def delete_quotation(self, quotation_id: str):
        """
        Delete a quotation
        """
        try:
            deleted = await self.quotation_service.delete_quotation(quotation_id)
            
            if not deleted:
                return {
                    "success": False,
                    "error": "Quotation not found",
                }
            
            return {
                "success": True,
                "message": "Quotation deleted successfully"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }

    async def send_to_zoho(self, quotation_id: str):
        """
        Fetch a quotation and send it to Zoho Books as an Estimate
        """
        try:
            # 1. Fetch quotation from database
            quotation = await self.quotation_service.get_quotation_by_id(quotation_id)
            
            if not quotation:
                return {"success": False, "error": "Quotation not found in database."}
            
            # 2. Verify it has a Zoho Customer ID
            if not quotation.get("customer", {}).get("zohoCustomerId"):
                return {"success": False, "error": "This quotation does not have a Zoho Customer ID assigned."}

            # 3. Create the Estimate in Zoho
            estimate = await self.zoho_service.create_estimate(quotation)

            # 4. Update the Quotation status in your MongoDB to lock it
            update_data = QuotationUpdate(
                status="sent_to_zoho",
                customer=quotation.get("customer"),
                items=quotation.get("items"),
                totalPrice=quotation.get("totalPrice")
            )
            await self.quotation_service.update_quotation(quotation_id, update_data)

            return {
                "success": True,
                "message": "Quotation successfully sent to Zoho Books as an Estimate!",
                "data": estimate
            }

        except Exception as e:
            print(f"[ERROR] send_to_zoho failed: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }