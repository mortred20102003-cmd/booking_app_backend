from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session
from typing import Optional
import requests
import uuid
from datetime import datetime
from pydantic import BaseModel

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.schemas.boarding_house_schema import BoardingHouseCreate, BoardingHouseResponse
from app.schemas.booking_schema import BookingCreate, BookingResponse, BookingUpdate
from app.services.boarding_house_service import (
    create_boarding_house,
    get_all_boarding_houses,
    get_boarding_house_by_id,
    update_boarding_house,
    delete_boarding_house,
    get_my_boarding_houses,
)
from app.services.review_service import get_average_rating
from app.services.favorite_service import (
    add_favorite,
    remove_favorite,
    get_user_favorites,
    is_favorited
)
from app.services.recently_viewed_service import (
    add_recently_viewed,
    get_recently_viewed,
    clear_recently_viewed
)
from app.services.message_service import (
    send_message,
    get_conversation,
    get_user_conversations,
    update_user_contact,
    get_user_contact
)
from app.services.booking_service import (
    create_booking,
    get_my_bookings,
    update_booking_status,
    get_booking_dates,
    get_notifications,
    mark_notification_read
)
from app.models.review import Review
from app.models.boarding_house import BoardingHouse
from app.models.favorite import Favorite
from app.models.recently_viewed import RecentlyViewed
from app.models.message import Message
from app.models.booking import Booking, Notification
from app.core.config import settings

# Request model for sending messages
class MessageRequest(BaseModel):
    receiver_id: int
    boarding_house_id: int
    message: str

router = APIRouter(prefix="/boarding-houses", tags=["Boarding Houses"])

# ==================== HOUSE ENDPOINTS ====================

# ✅ CREATE - Matches Flutter app
@router.post("/", response_model=BoardingHouseResponse)
def create_house(
    data: BoardingHouseCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return create_boarding_house(db, data, current_user.id)

# ✅ GET ALL - For home screen with filters
@router.get("/", response_model=list[dict])
def get_all_houses(
    db: Session = Depends(get_db),
    max_price: Optional[float] = Query(None),
    wifi: Optional[bool] = Query(None),
    min_price: Optional[float] = Query(None),
    min_beds: Optional[int] = Query(None),
    max_beds: Optional[int] = Query(None),
    gender: Optional[str] = Query(None),
    available: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
):
    houses = get_all_boarding_houses(
        db, 
        max_price=max_price, 
        wifi=wifi,
        min_price=min_price,
        min_beds=min_beds,
        max_beds=max_beds,
        gender=gender,
        available=available,
        search=search
    )
    
    result = []
    for house in houses:
        avg_rating = get_average_rating(db, house.id)
        review_count = db.query(Review).filter(Review.boarding_house_id == house.id).count()
        
        result.append({
            "id": house.id,
            "name": house.name,
            "price": float(house.price) if house.price else 0.0,
            "address": f"{house.latitude}, {house.longitude}" if house.latitude and house.longitude else "Location not set",
            "latitude": float(house.latitude) if house.latitude else None,
            "longitude": float(house.longitude) if house.longitude else None,
            "average_rating": float(avg_rating) if avg_rating else 0.0,
            "review_count": int(review_count),
            "is_available": bool(house.is_available) if house.is_available is not None else True,
            "beds": house.beds,
            "gender_allowed": house.gender_allowed,
            "wifi_available": house.wifi_available
        })
    
    return result

# ✅ UPLOAD IMAGE
@router.post("/{house_id}/upload-image")
async def upload_house_image(
    house_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    house = db.query(BoardingHouse).filter(BoardingHouse.id == house_id).first()
    if not house:
        raise HTTPException(status_code=404, detail="Boarding house not found")
    
    if house.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="You don't own this house")
    
    contents = await file.read()
    file_size = len(contents)
    
    if file_size > 200 * 1024:
        raise HTTPException(
            status_code=400, 
            detail=f"Image too large. Max size 200KB. Your file: {file_size / 1024:.1f}KB"
        )
    
    await file.seek(0)
    unique_id = str(uuid.uuid4())
    filename = f"house_{house_id}_{unique_id}.jpg"
    
    supabase_url = settings.SUPABASE_URL
    supabase_key = settings.SUPABASE_ANON_KEY
    
    headers = {
        "apikey": supabase_key,
        "Authorization": f"Bearer {supabase_key}",
    }
    
    storage_url = f"{supabase_url}/storage/v1/object/house_images/{filename}"
    file_content = await file.read()
    
    response = requests.post(
        storage_url,
        headers=headers,
        files={"file": (filename, file_content, file.content_type)}
    )
    
    if response.status_code not in [200, 201]:
        raise HTTPException(
            status_code=400, 
            detail=f"Upload failed: {response.text}"
        )
    
    image_url = f"{supabase_url}/storage/v1/object/public/house_images/{filename}"
    
    return {
        "success": True,
        "image_url": image_url,
        "file_size_kb": round(file_size / 1024, 1),
        "message": "Image uploaded successfully"
    }

# ✅ GET MY HOUSES - For landlord profile
@router.get("/my")
def my_boarding_houses(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    return get_my_boarding_houses(db, current_user.id)

# ✅ GET SINGLE - For detail screen
@router.get("/{house_id}")
def get_single_house(house_id: int, db: Session = Depends(get_db)):
    house = get_boarding_house_by_id(db, house_id)
    
    if not house:
        raise HTTPException(status_code=404, detail="Boarding house not found")
    
    avg_rating = get_average_rating(db, house_id)
    review_count = db.query(Review).filter(Review.boarding_house_id == house_id).count()
    
    return {
        "id": house.id,
        "name": house.name,
        "description": house.description,
        "price": float(house.price) if house.price else 0.0,
        "beds": int(house.beds) if house.beds else 1,
        "gender_allowed": house.gender_allowed,
        "wifi_available": bool(house.wifi_available) if house.wifi_available is not None else False,
        "is_available": bool(house.is_available) if house.is_available is not None else True,
        "latitude": float(house.latitude) if house.latitude else None,
        "longitude": float(house.longitude) if house.longitude else None,
        "average_rating": float(avg_rating) if avg_rating else 0.0,
        "review_count": int(review_count),
        "owner_id": house.owner_id
    }

# ==================== FAVORITE ENDPOINTS ====================

@router.post("/{house_id}/favorite")
def add_to_favorites(
    house_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return add_favorite(db, current_user.id, house_id)

@router.delete("/{house_id}/favorite")
def remove_from_favorites(
    house_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return remove_favorite(db, current_user.id, house_id)

@router.get("/favorites/my")
def get_my_favorites(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return get_user_favorites(db, current_user.id)

@router.get("/{house_id}/favorite/status")
def check_favorite_status(
    house_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return {"is_favorited": is_favorited(db, current_user.id, house_id)}

# ==================== RECENTLY VIEWED ENDPOINTS ====================

@router.post("/{house_id}/recently-viewed")
def add_to_recently_viewed(
    house_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return add_recently_viewed(db, current_user.id, house_id)

@router.get("/recently-viewed/my")
def get_my_recently_viewed(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return get_recently_viewed(db, current_user.id)

@router.delete("/recently-viewed/clear")
def clear_my_recently_viewed(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return clear_recently_viewed(db, current_user.id)

# ==================== MESSAGE ENDPOINTS ====================

@router.post("/messages/send")
def send_new_message(
    request: MessageRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return send_message(db, current_user.id, request.receiver_id, request.boarding_house_id, request.message)

@router.get("/messages/conversation")
def get_conversation_history(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    other_user_id: int = Query(...),
    house_id: int = Query(...),
):
    return get_conversation(db, current_user.id, other_user_id, house_id)

@router.get("/messages/conversations")
def get_my_conversations(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return get_user_conversations(db, current_user.id)

# ==================== CONTACT INFO ENDPOINTS ====================

@router.put("/users/contact")
def update_my_contact(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    phone_number: Optional[str] = None,
    contact_email: Optional[str] = None,
):
    return update_user_contact(db, current_user.id, phone_number, contact_email)

@router.get("/users/{user_id}/contact")
def get_contact_info(
    user_id: int,
    db: Session = Depends(get_db),
):
    return get_user_contact(db, user_id)

# ==================== BOOKING ENDPOINTS ====================

@router.post("/bookings", response_model=BookingResponse)
def create_new_booking(
    booking_data: BookingCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return create_booking(db, current_user.id, booking_data)

@router.get("/bookings/my")
def get_my_bookings_list(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    role = "landlord" if current_user.role == "landlord" else "tenant"
    return get_my_bookings(db, current_user.id, role)

@router.put("/bookings/{booking_id}/status")
def update_booking_status_endpoint(
    booking_id: int,
    status_update: BookingUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    role = "landlord" if current_user.role == "landlord" else "tenant"
    return update_booking_status(db, booking_id, current_user.id, role, status_update.status)

@router.get("/{house_id}/available-dates")
def get_available_dates(
    house_id: int,
    db: Session = Depends(get_db),
):
    return get_booking_dates(db, house_id)

@router.get("/notifications/my")
def get_my_notifications(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return get_notifications(db, current_user.id)

@router.put("/notifications/{notification_id}/read")
def mark_notification_read_endpoint(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    return mark_notification_read(db, notification_id, current_user.id)

# ==================== UPDATE & DELETE ENDPOINTS ====================

@router.put("/{house_id}", response_model=BoardingHouseResponse)
def update_house(
    house_id: int,
    data: BoardingHouseCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    result = update_boarding_house(db, house_id, data, current_user.id)
    
    if result is None:
        raise HTTPException(status_code=404, detail="Boarding house not found")
    if result == "unauthorized":
        raise HTTPException(status_code=403, detail="Not allowed")
    
    return result

@router.delete("/{house_id}")
def delete_house(
    house_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    result = delete_boarding_house(db, house_id, current_user.id)
    
    if result is None:
        raise HTTPException(status_code=404, detail="Boarding house not found")
    if result == "unauthorized":
        raise HTTPException(status_code=403, detail="Not allowed")
    
    return {"message": "Boarding house deleted successfully"}