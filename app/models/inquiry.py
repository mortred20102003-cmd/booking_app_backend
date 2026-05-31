from sqlalchemy import Column, Integer, String, ForeignKey
from app.core.database import Base

class Inquiry(Base):
    __tablename__ = "inquiries"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    boarding_house_id = Column(Integer, ForeignKey("boarding_houses.id"), nullable=False)

    message = Column(String, nullable=False)
    status = Column(String, default="pending")  # pending / replied / closed