from sqlalchemy import Column, Integer, String, Float, Boolean, Text, ForeignKey
from app.core.database import Base

class BoardingHouse(Base):
    __tablename__ = "boarding_houses"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=False)
    
    # ✅ NEW COLUMNS - Add these
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    is_available = Column(Boolean, default=True)
    
    # Existing columns
    beds = Column(Integer, default=1)
    gender_allowed = Column(String, default="any")
    wifi_available = Column(Boolean, default=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Remove or comment out old location column if exists
    # location = Column(String, nullable=True)  # Remove this line