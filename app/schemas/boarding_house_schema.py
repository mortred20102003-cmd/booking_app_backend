from pydantic import BaseModel
from typing import Optional

class BoardingHouseCreate(BaseModel):
    name: str  # ✅ Changed from 'title' to 'name'
    description: Optional[str] = None
    price: float
    beds: int = 1
    gender_allowed: str = "any"
    wifi_available: bool = False
    is_available: bool = True  # ✅ Add this field
    latitude: float  # ✅ Make required, not optional
    longitude: float  # ✅ Make required, not optional

class BoardingHouseResponse(BaseModel):
    id: int
    name: str
    price: float
    latitude: float
    longitude: float
    is_available: bool

    class Config:
        from_attributes = True