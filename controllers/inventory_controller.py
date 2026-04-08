"""
Inventory Controller - Handles inventory API logic
"""
from services.inventory_service import InventoryService
from models.inventory_model import InventoryItemCreate
from typing import List, Dict, Any


class InventoryController:
    def __init__(self):
        self.inventory_service = InventoryService()

    async def get_all_items(self, category: str = None, skip: int = 0, limit: int = 100):
        """
        Get all inventory items
        """
        try:
            items = await self.inventory_service.get_all_items(
                category=category,
                skip=skip,
                limit=limit
            )
            return {
                "success": True,
                "data": items,
                "count": len(items),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": [],
            }

    async def import_items(self, items: List[Dict[str, Any]]):
        """
        Import items from Zoho into product catalog
        """
        try:
            result = await self.inventory_service.import_zoho_items(items)
            return result
        except Exception as e:
            return {
                "success": False,
                "message": f"Import error: {str(e)}",
                "count": 0,
            }

    async def sync_inventory(self):
        """
        Sync inventory with Zoho
        Updates prices, stock, and names
        """
        try:
            result = await self.inventory_service.sync_with_zoho()
            return result
        except Exception as e:
            return {
                "success": False,
                "message": f"Sync error: {str(e)}",
                "synced_count": 0,
            }
