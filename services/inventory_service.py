"""
Inventory Service - Handles database operations for inventory items
"""
from database.connection import get_database
from models.inventory_model import InventoryItemCreate, InventoryItemUpdate
from services.zoho_service import ZohoService
from datetime import datetime
from bson import ObjectId
from typing import List, Dict, Any, Optional
import uuid
import asyncio


class InventoryService:
    def __init__(self):
        self.zoho_service = ZohoService()

    # 🚨 FIX: Helper method to prevent FastAPI 500 Serialization Errors
    def _serialize_doc(self, doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Converts MongoDB ObjectId to string for JSON serialization"""
        if doc and "_id" in doc:
            doc["_id"] = str(doc["_id"])
        return doc

    async def create_item(self, item_data: InventoryItemCreate) -> Dict[str, Any]:
        """
        Create a new inventory item in MongoDB
        """
        db = get_database()
        
        item_dict = item_data.dict()
        item_dict["id"] = str(uuid.uuid4())
        item_dict["createdAt"] = datetime.now()
        item_dict["updatedAt"] = datetime.now()
        
        result = await db.inventoryItems.insert_one(item_dict)
        item_dict["_id"] = str(result.inserted_id)
        
        return item_dict

    async def create_items_batch(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Insert multiple items into MongoDB
        """
        db = get_database()
        
        documents = []
        
        for item in items:
            doc = item.copy()
            doc["id"] = str(uuid.uuid4())
            doc["createdAt"] = datetime.now()
            doc["updatedAt"] = datetime.now()
            documents.append(doc)
        
        if documents:
            result = await db.inventoryItems.insert_many(documents)
            for doc in documents:
                doc["_id"] = str(doc["_id"])
            print(f"✓ Inserted {len(result.inserted_ids)} items into database")
        
        return documents

    async def get_all_items(self, 
                          category: Optional[str] = None,
                          skip: int = 0,
                          limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get all inventory items with optional filtering
        """
        db = get_database()
        
        query = {}
        # Ensure we don't accidentally filter out everything if the frontend sends "all"
        if category and category != 'all':
            query["category"] = category
        
        items = await db.inventoryItems.find(query).skip(skip).limit(limit).to_list(None)
        
        # Apply the fix to every item in the list before returning
        return [self._serialize_doc(item) for item in items]

    async def get_item_by_id(self, item_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific item by ID
        """
        db = get_database()
        item = await db.inventoryItems.find_one({"id": item_id})
        return self._serialize_doc(item)

    async def get_items_by_zoho_ids(self, zoho_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Get items that have Zoho IDs (used to find duplicates)
        """
        try:
            db = get_database()
            
            if not zoho_ids:
                print("[INFO] No Zoho IDs provided to search")
                return []
            
            print(f"[INFO] Searching database for {len(zoho_ids)} Zoho IDs...")
            items = await db.inventoryItems.find({
                "zohoItemId": {"$in": zoho_ids}
            }).to_list(None)
            
            print(f"[INFO] Found {len(items)} existing items in database")
            return [self._serialize_doc(item) for item in items]
            
        except Exception as e:
            print(f"[ERROR] Error querying database for Zoho IDs: {str(e)}")
            import traceback
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            raise

    async def update_item(self, item_id: str, update_data: InventoryItemUpdate) -> Optional[Dict[str, Any]]:
        """
        Update an existing item
        """
        db = get_database()
        
        update_dict = update_data.dict(exclude_unset=True)
        update_dict["updatedAt"] = datetime.now()
        
        result = await db.inventoryItems.find_one_and_update(
            {"id": item_id},
            {"$set": update_dict},
            return_document=True
        )
        
        return self._serialize_doc(result)

    async def delete_item(self, item_id: str) -> bool:
        """
        Delete an item
        """
        db = get_database()
        result = await db.inventoryItems.delete_one({"id": item_id})
        return result.deleted_count > 0

    async def get_new_items_from_zoho(self) -> List[Dict[str, Any]]:
        """
        Fetch items from Zoho that are NOT in our database
        """
        try:
            print("[INFO] InventoryService.get_new_items_from_zoho() started")
            
            print("[INFO] Fetching items from Zoho service...")
            zoho_items = await self.zoho_service.fetch_items_from_zoho()
            print(f"[INFO] Zoho service returned {len(zoho_items)} items")
            
            if len(zoho_items) == 0:
                print("[INFO] No items returned from Zoho")
                return []
            
            zoho_item_ids = []
            for item in zoho_items:
                if "item_id" in item and item["item_id"]:
                    zoho_item_ids.append(item["item_id"])
            print(f"[INFO] Extracted {len(zoho_item_ids)} Zoho item IDs")
            
            print("[INFO] Checking database for existing items...")
            existing_items = []
            if zoho_item_ids:
                existing_items = await self.get_items_by_zoho_ids(zoho_item_ids)
                
            existing_zoho_ids = []
            for item in existing_items:
                if "zohoItemId" in item and item["zohoItemId"]:
                    existing_zoho_ids.append(item["zohoItemId"])
            print(f"[INFO] Database has {len(existing_zoho_ids)} existing items")
            
            new_items = []
            for item in zoho_items:
                if "item_id" in item and item["item_id"] not in existing_zoho_ids:
                    new_items.append(item)
            print(f"[INFO] Found {len(new_items)} items not in database")
            
            formatted_items = []
            for idx, item in enumerate(new_items):
                try:
                    formatted = await self.zoho_service.format_zoho_item(item)
                    formatted_items.append(formatted)
                except Exception as format_error:
                    print(f"[WARNING] Failed to format item {idx}: {format_error}")
                    continue
            
            print(f"[SUCCESS] Formatted {len(formatted_items)} items successfully")
            return formatted_items
            
        except Exception as e:
            import traceback
            error_msg = f"Error in get_new_items_from_zoho: {str(e)}"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            raise Exception(error_msg)

    async def import_zoho_items(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Import items from Zoho into inventory
        """
        try:
            for item in items:
                item["zohoLastSyncedAt"] = datetime.now()
            
            imported = await self.create_items_batch(items)
            
            return {
                "success": True,
                "message": f"Successfully imported {len(imported)} items",
                "count": len(imported),
            }
            
        except Exception as e:
            print(f"✗ Error importing items: {e}")
            return {
                "success": False,
                "message": f"Error importing items: {str(e)}",
                "count": 0,
            }

    async def sync_with_zoho(self) -> Dict[str, Any]:
        """
        Sync inventory items with Zoho
        Updates price, stock, and name for items with zohoItemId
        Uses concurrent API calls for better performance
        """
        try:
            db = get_database()
            
            items_to_sync = await db.inventoryItems.find({
                "zohoItemId": {"$exists": True, "$ne": None, "$ne": ""}
            }).to_list(None)
            
            if not items_to_sync:
                return {
                    "success": True,
                    "message": "No items to sync",
                    "synced_count": 0,
                    "syncedIds": []
                }
            
            print(f"[INFO] Starting sync for {len(items_to_sync)} items from Zoho...")
            
            # 🚨 FIX: Use asyncio.gather() to make concurrent API calls instead of sequential
            sync_tasks = []
            for item in items_to_sync:
                task = self._sync_single_item(item, db)
                sync_tasks.append(task)
            
            # Execute all tasks concurrently and collect results
            results = await asyncio.gather(*sync_tasks, return_exceptions=True)
            
            synced_count = 0
            synced_ids = []
            
            for result in results:
                if isinstance(result, dict) and result.get("success"):
                    synced_count += 1
                    synced_ids.append(result.get("item_id"))
                elif isinstance(result, Exception):
                    print(f"[ERROR] Sync task failed: {result}")
                    
            print(f"[SUCCESS] Synced {synced_count} items with Zoho")
            
            return {
                "success": True,
                "message": f"Successfully synced {synced_count} items",
                "synced_count": synced_count,
                "syncedIds": synced_ids
            }
            
        except Exception as e:
            print(f"✗ Error during sync: {e}")
            import traceback
            print(traceback.format_exc())
            return {
                "success": False,
                "message": f"Sync error: {str(e)}",
                "synced_count": 0,
                "syncedIds": []
            }
    
    async def _sync_single_item(self, item: Dict[str, Any], db) -> Dict[str, Any]:
        """
        Helper method to sync a single item with Zoho
        """
        try:
            zoho_item = await self.zoho_service.get_item_by_zoho_id(
                item.get("zohoItemId")
            )
            
            if zoho_item:
                update_data = {
                    "name": zoho_item.get("name", item.get("name")),
                    "price": float(zoho_item.get("rate", item.get("price"))),
                    "stock": int(zoho_item.get("stock_on_hand", item.get("stock"))),
                    "zohoLastSyncedAt": datetime.now(),
                }
                
                await db.inventoryItems.update_one(
                    {"id": item.get("id")},
                    {"$set": update_data}
                )
                
                return {
                    "success": True,
                    "item_id": item.get("id")
                }
            else:
                print(f"[WARNING] Zoho item not found: {item.get('zohoItemId')}")
                return {
                    "success": False,
                    "item_id": item.get("id")
                }
                
        except Exception as e:
            print(f"✗ Error syncing item {item.get('zohoItemId')}: {e}")
            return {
                "success": False,
                "item_id": item.get("id"),
                "error": str(e)
            }