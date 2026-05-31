from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.recently_viewed import RecentlyViewed
from app.models.boarding_house import BoardingHouse
from datetime import datetime

def add_recently_viewed(db: Session, user_id: int, house_id: int):
    # Check if already exists
    existing = db.query(RecentlyViewed).filter(
        RecentlyViewed.user_id == user_id,
        RecentlyViewed.boarding_house_id == house_id
    ).first()
    
    if existing:
        # Update timestamp
        existing.viewed_at = datetime.now()
    else:
        # Add new
        recent = RecentlyViewed(user_id=user_id, boarding_house_id=house_id)
        db.add(recent)
    
    db.commit()
    
    # Keep only last 10 viewed houses
    recent_count = db.query(RecentlyViewed).filter(RecentlyViewed.user_id == user_id).count()
    if recent_count > 10:
        # Delete oldest
        oldest = db.query(RecentlyViewed).filter(
            RecentlyViewed.user_id == user_id
        ).order_by(RecentlyViewed.viewed_at.asc()).first()
        if oldest:
            db.delete(oldest)
            db.commit()
    
    return {"message": "Added to recently viewed"}

def get_recently_viewed(db: Session, user_id: int, limit: int = 10):
    recent_items = db.query(RecentlyViewed).filter(
        RecentlyViewed.user_id == user_id
    ).order_by(desc(RecentlyViewed.viewed_at)).limit(limit).all()
    
    result = []
    for item in recent_items:
        house = db.query(BoardingHouse).filter(BoardingHouse.id == item.boarding_house_id).first()
        if house:
            result.append({
                "id": house.id,
                "name": house.name,
                "price": house.price,
                "latitude": house.latitude,
                "longitude": house.longitude,
                "is_available": house.is_available,
                "viewed_at": item.viewed_at
            })
    
    return result

def clear_recently_viewed(db: Session, user_id: int):
    db.query(RecentlyViewed).filter(RecentlyViewed.user_id == user_id).delete()
    db.commit()
    return {"message": "Recently viewed cleared"}