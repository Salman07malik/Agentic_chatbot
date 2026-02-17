# schemas/api.py
"""
Pydantic models for API request and response validation.
"""

from pydantic import BaseModel
from typing import Optional


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    user_id: Optional[str] = None
    message: str


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    user_id: str
    response: str
    phase: str  # "qa", "data_collection", or "complete"
    data_collection_complete: bool
    collected_fields: dict  # Shows what's been collected


class UserSession(BaseModel):
    """Model representing a user session."""
    user_id: str
    phase: str = "qa"  # "qa" -> "data_collection" -> "complete"
    full_name: Optional[str] = None
    age: Optional[str] = None
    phone_number: Optional[str] = None
    postal_code: Optional[str] = None
    current_field: Optional[str] = None  # Which field we're currently collecting
    data_collection_complete: bool = False
    created_at: str
    last_active: str

