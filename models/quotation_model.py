"""
Pydantic models for Quotations
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime


class CustomerInfo(BaseModel):
    """Customer information in quotation"""
    name: Optional[str] = None
    email: Optional[str] = None
    contactPerson: Optional[str] = None
    notes: Optional[str] = None
    zohoCustomerId: Optional[str] = None


class QuotationBase(BaseModel):
    """Base quotation model with common fields"""
    status: str = "draft"
    customer: Optional[Dict[str, Any]] = None
    items: List[Dict[str, Any]] = Field(default_factory=list)
    totalPrice: float = 0.0
    createdBy: Optional[str] = None


class QuotationCreate(QuotationBase):
    """Model for quotation creation"""
    pass


class QuotationUpdate(BaseModel):
    """Model for quotation update"""
    status: Optional[str] = None
    customer: Optional[Dict[str, Any]] = None
    items: Optional[List[Dict[str, Any]]] = None
    totalPrice: Optional[float] = None


class Quotation(QuotationBase):
    """Model for quotation response"""
    id: str = Field(alias="_id")
    createdAt: datetime
    updatedAt: datetime

    model_config = ConfigDict(populate_by_name=True)
