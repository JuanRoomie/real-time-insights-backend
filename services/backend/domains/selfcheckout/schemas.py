# domains/self_checkout/schemas.py
from pydantic import BaseModel, Field, conint
from typing import List, Optional
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel

class BindSessionPayload(BaseModel):
    session_id: UUID

class StationSessionResponse(BaseModel):
    station_id: str
    session_id: UUID
# --------- Requests ---------
class SessionStartRequest(BaseModel):
    # Se puede extender con station_id, cashier_id, etc.
    pass

class ScanRequest(BaseModel):
    product_code: str = Field(min_length=1)
    name: str = Field(min_length=1)
    unit_price_cents: conint(ge=0)
    detection_id: Optional[str] = Field(None, description="Idempotency key (del pipeline)")
    source: str = Field(default="vision")

class RemoveRequest(BaseModel):
    product_code: str
    quantity: conint(ge=1) = 1

# --------- Responses ---------
class CartItem(BaseModel):
    product_code: str
    name: str
    unit_price_cents: int
    quantity: int
    subtotal_cents: int

class SessionSummary(BaseModel):
    session_id: str
    status: str
    started_at: datetime
    closed_at: Optional[datetime] = None
    items: List[CartItem]
    total_cents: int

class ScanResponse(BaseModel):
    last_item: CartItem
    cart: SessionSummary
