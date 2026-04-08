"""
Quotation Service - Handles database operations for quotations
"""
from database.connection import get_database
from models.quotation_model import QuotationCreate, QuotationUpdate
from datetime import datetime
from bson import ObjectId
from typing import List, Dict, Any, Optional
import uuid


class QuotationService:
    def __init__(self):
        pass

    # 🚨 Helper method to prevent FastAPI 500 Serialization Errors
    def _serialize_doc(self, doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Converts MongoDB ObjectId to string and maps _id to id for frontend"""
        if doc and "_id" in doc:
            doc["id"] = str(doc.pop("_id"))  # Extracts _id and renames it to id
        return doc

    async def create_quotation(self, quotation_data: QuotationCreate) -> Dict[str, Any]:
        """
        Create a new quotation in MongoDB
        """
        db = get_database()
        
        quotation_dict = quotation_data.dict()
        quotation_dict["createdAt"] = datetime.now()
        quotation_dict["updatedAt"] = datetime.now()
        
        # Ensure defaults for empty customer and items
        if quotation_dict.get("customer") is None:
            quotation_dict["customer"] = {}
        if quotation_dict.get("items") is None:
            quotation_dict["items"] = []
        
        result = await db.quotations.insert_one(quotation_dict)
        quotation_dict["id"] = str(result.inserted_id)  # Add id for frontend
        if "_id" in quotation_dict:
            del quotation_dict["_id"]  # Remove _id so only id is returned
        
        return quotation_dict

    async def get_all_quotations(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get all quotations sorted by createdAt descending
        """
        db = get_database()
        
        quotations = await db.quotations.find().sort("createdAt", -1).skip(skip).limit(limit).to_list(None)
        
        # Apply the fix to every quotation in the list before returning
        return [self._serialize_doc(q) for q in quotations]

    async def get_quotation_by_id(self, quotation_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific quotation by ID
        """
        db = get_database()
        
        # Try to convert to ObjectId if it looks like one, otherwise treat as string
        try:
            query = {"_id": ObjectId(quotation_id)}
        except:
            query = {"_id": quotation_id}
        
        quotation = await db.quotations.find_one(query)
        return self._serialize_doc(quotation)

    async def update_quotation(self, quotation_id: str, update_data: QuotationUpdate) -> Optional[Dict[str, Any]]:
        """
        Update an existing quotation
        Overwrites customer, items, totalPrice, and status fields
        """
        db = get_database()
        
        # Try to convert to ObjectId if it looks like one, otherwise treat as string
        try:
            query = {"_id": ObjectId(quotation_id)}
        except:
            query = {"_id": quotation_id}
        
        update_dict = update_data.dict(exclude_unset=True)
        update_dict["updatedAt"] = datetime.now()
        
        result = await db.quotations.find_one_and_update(
            query,
            {"$set": update_dict},
            return_document=True
        )
        
        return self._serialize_doc(result)

    async def delete_quotation(self, quotation_id: str) -> bool:
        """
        Delete a quotation by ID
        """
        db = get_database()
        
        # Try to convert to ObjectId if it looks like one, otherwise treat as string
        try:
            query = {"_id": ObjectId(quotation_id)}
        except:
            query = {"_id": quotation_id}
        
        result = await db.quotations.delete_one(query)
        return result.deleted_count > 0
