"""
Zoho Controller - Handles Zoho-related API logic
"""
from services.inventory_service import InventoryService
from services.zoho_service import ZohoService
import traceback


class ZohoController:
    def __init__(self):
        self.inventory_service = InventoryService()
        self.zoho_service = ZohoService()

    async def get_new_items(self):
        """
        Get new items from Zoho (not in database)
        """
        try:
            print("[INFO] ZohoController.get_new_items() called")
            items = await self.inventory_service.get_new_items_from_zoho()
            print(f"[SUCCESS] Retrieved {len(items)} new items")
            return {
                "success": True,
                "data": items,
                "count": len(items),
            }
        except Exception as e:
            error_msg = str(e)
            print(f"[ERROR] ZohoController.get_new_items() failed: {error_msg}")
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            return {
                "success": False,
                "error": error_msg,
                "data": [],
                "count": 0,
            }

    async def exchange_token(self, code: str, state: str):
        """
        Exchange authorization code for access token
        This would be implemented if using OAuth redirect flow
        """
        # NOTE: This is for future OAuth implementation
        # Currently tokens are managed via .env
        return {
            "success": False,
            "error": "Token exchange endpoint not implemented yet",
        }

    async def get_customers(self):
        """
        Get all customers from Zoho Books
        """
        try:
            print("[INFO] ZohoController.get_customers() called")
            customers = await self.zoho_service.get_zoho_customers()
            print(f"[SUCCESS] Retrieved {len(customers)} customers")
            return {
                "success": True,
                "data": customers,
                "count": len(customers),
            }
        except Exception as e:
            error_msg = str(e)
            print(f"[ERROR] ZohoController.get_customers() failed: {error_msg}")
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            return {
                "success": False,
                "error": error_msg,
                "data": [],
                "count": 0,
            }
