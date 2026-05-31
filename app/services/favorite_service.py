from sqlalchemy.orm import Session
from app.models.favorite import Favorite
from app.models.boarding_house import BoardingHouse
from fastapi import HTTPException, status

def add_favorite(db: Session, user_id: int, house_id: int):
    # Check if already favorited
    existing = db.query(Favorite).filter(
        Favorite.user_id == user_id,
        Favorite.boarding_house_id == house_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Already favorited")
    
    # Check if house exists
    house = db.query(BoardingHouse).filter(BoardingHouse.id == house_id).first()
    if not house:
        raise HTTPException(status_code=404, detail="House not found")
    
    favorite = Favorite(user_id=user_id, boarding_house_id=house_id)
    db.add(favorite)
    db.commit()
    db.refresh(favorite)
    
    return {"message": "Added to favorites", "favorite_id": favorite.id}

def remove_favorite(db: Session, user_id: int, house_id: int):
    favorite = db.query(Favorite).filter(
        Favorite.user_id == user_id,
        Favorite.boarding_house_id == house_id
    ).first()
    
    if not favorite:
        raise HTTPException(status_code=404, detail="Favorite not found")
    
    db.delete(favorite)
    db.commit()
    
    return {"message": "Removed from favorites"}

def get_user_favorites(db: Session, user_id: int):
    favorites = db.query(Favorite).filter(Favorite.user_id == user_id).all()
    
    result = []
    for fav in favorites:
        house = db.query(BoardingHouse).filter(BoardingHouse.id == fav.boarding_house_id).first()
        if house:
            result.append({
                "id": house.id,
                "name": house.name,
                "price": house.price,
                "latitude": house.latitude,
                "longitude": house.longitude,
                "is_available": house.is_available,
                "favorited_at": fav.created_at
            })
    
    return result

def is_favorited(db: Session, user_id: int, house_id: int):
    favorite = db.query(Favorite).filter(
        Favorite.user_id == user_id,
        Favorite.boarding_house_id == house_id
    ).first()
    
    return favorite is not None