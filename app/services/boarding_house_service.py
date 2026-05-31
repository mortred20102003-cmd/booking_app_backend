from sqlalchemy.orm import Session
from app.models.boarding_house import BoardingHouse
from app.schemas.boarding_house_schema import BoardingHouseCreate
from app.models.user import User

def create_boarding_house(
    db: Session,
    data: BoardingHouseCreate,
    owner_id: int
):
    # Upgrade user role to landlord
    user = db.query(User).filter(User.id == owner_id).first()
    if user and user.role != "landlord":
        user.role = "landlord"
        db.commit()

    # Create boarding house
    new_house = BoardingHouse(
        name=data.name,
        description=data.description,
        price=data.price,
        beds=data.beds,
        gender_allowed=data.gender_allowed,
        wifi_available=data.wifi_available,
        is_available=data.is_available,
        latitude=data.latitude,
        longitude=data.longitude,
        owner_id=owner_id
    )

    db.add(new_house)
    db.commit()
    db.refresh(new_house)

    return new_house

def get_all_boarding_houses(
    db: Session,
    max_price: float = None,
    wifi: bool = None,
    min_price: float = None,
    min_beds: int = None,
    max_beds: int = None,
    gender: str = None,
    available: bool = None,
    search: str = None
):
    query = db.query(BoardingHouse)

    # Search by name or description
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (BoardingHouse.name.ilike(search_term)) | 
            (BoardingHouse.description.ilike(search_term))
        )

    # Price filters
    if min_price is not None:
        query = query.filter(BoardingHouse.price >= min_price)
    if max_price is not None:
        query = query.filter(BoardingHouse.price <= max_price)

    # Bed filters
    if min_beds is not None:
        query = query.filter(BoatingHouse.beds >= min_beds)
    if max_beds is not None:
        query = query.filter(BoardingHouse.beds <= max_beds)

    # Gender filter
    if gender is not None and gender != 'any':
        query = query.filter(BoardingHouse.gender_allowed == gender)

    # WiFi filter
    if wifi is not None and wifi:
        query = query.filter(BoardingHouse.wifi_available == True)

    # Availability filter
    if available is not None and available:
        query = query.filter(BoardingHouse.is_available == True)

    # Order by newest first
    query = query.order_by(BoardingHouse.id.desc())

    return query.all()

def get_boarding_house_by_id(db: Session, house_id: int):
    return db.query(BoardingHouse).filter(BoardingHouse.id == house_id).first()

def get_my_boarding_houses(db: Session, owner_id: int):
    return db.query(BoardingHouse).filter(
        BoardingHouse.owner_id == owner_id
    ).order_by(BoardingHouse.id.desc()).all()

def update_boarding_house(
    db: Session,
    house_id: int,
    data: BoardingHouseCreate,
    user_id: int
):
    house = db.query(BoardingHouse).filter(BoardingHouse.id == house_id).first()
    
    if not house:
        return None
    
    if house.owner_id != user_id:
        return "unauthorized"
    
    # Update fields
    house.name = data.name
    house.description = data.description
    house.price = data.price
    house.beds = data.beds
    house.gender_allowed = data.gender_allowed
    house.wifi_available = data.wifi_available
    house.is_available = data.is_available
    house.latitude = data.latitude
    house.longitude = data.longitude
    
    db.commit()
    db.refresh(house)
    
    return house

def delete_boarding_house(
    db: Session,
    house_id: int,
    user_id: int
):
    house = db.query(BoardingHouse).filter(BoardingHouse.id == house_id).first()
    
    if not house:
        return None
    
    if house.owner_id != user_id:
        return "unauthorized"
    
    db.delete(house)
    db.commit()
    
    return True