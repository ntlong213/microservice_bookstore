"""Pydantic request/response schemas for the AI service."""
from typing import Literal, Optional
from pydantic import BaseModel


class BehaviorEvent(BaseModel):
    user_id: str
    product_id: str
    action: Literal[
        'view',
        'click',
        'add_to_cart',
        'purchase',
        'wishlist',
        'compare',
        'review',
        'share',
    ]
    timestamp: Optional[int] = None


class ChatbotRequest(BaseModel):
    user_id: Optional[str] = None
    message: str
    top_k: int = 5


class RecommendItem(BaseModel):
    product_id: str
    name: str
    price: float
    score: float
