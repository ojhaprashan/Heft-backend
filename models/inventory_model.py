"""
Pydantic models for Inventory Items
"""
from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

class InventoryItemBase(BaseModel):
    name: str
    price: float
    stock: int = 0
    category: str = ""
    subtype: str = ""
    size: Optional[float] = None
    swl: Optional[float] = None
    brand: str = "HEFT"
    compatibleSizes: List[float] = []


class InventoryItemCreate(InventoryItemBase):
    zohoItemId: Optional[str] = None
    zohoLastSyncedAt: Optional[datetime] = None


class InventoryItemUpdate(BaseModel):
    name: Optional[str] = None
    price: Optional[float] = None
    stock: Optional[int] = None
    category: Optional[str] = None
    subtype: Optional[str] = None
    size: Optional[float] = None
    swl: Optional[float] = None
    brand: Optional[str] = None
    compatibleSizes: Optional[List[float]] = None
    zohoLastSyncedAt: Optional[datetime] = None


class InventoryItem(InventoryItemBase):
    id: str
    zohoItemId: Optional[str] = None
    zohoLastSyncedAt: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
