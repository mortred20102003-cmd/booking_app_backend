from pydantic import BaseModel
from datetime import date
from typing import Optional

class BookingCreate(BaseModel):
    boarding_house_id: int
    check_in_date: date
    check_out_date: date
    number_of_guests: int = 1
    special_requests: Optional[str] = None

class BookingResponse(BaseModel):
    id: int
    tenant_id: int
    landlord_id: int
    boarding_house_id: int
    check_in_date: date
    check_out_date: date
    total_price: float
    number_of_guests: int
    status: str
    special_requests: Optional[str] = None
    created_at: str
    
    class Config:
        from_attributes = True

class BookingUpdate(BaseModel):
    status: str  # confirmed, cancelled, completed

class NotificationResponse(BaseModel):
    id: int
    booking_id: int
    title: str
    message: str
    is_read: bool
    created_at: str