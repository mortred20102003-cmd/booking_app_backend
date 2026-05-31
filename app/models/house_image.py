from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.sql import func
from app.core.database import Base

class HouseImage(Base):
    __tablename__ = "house_images"
    
    id = Column(Integer, primary_key=True, index=True)
    boarding_house_id = Column(Integer, ForeignKey("boarding_houses.id", ondelete="CASCADE"))
    image_url = Column(String, nullable=False)
    display_order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())