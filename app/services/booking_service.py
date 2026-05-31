from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import date, datetime
from app.models.booking import Booking, Notification
from app.models.boarding_house import BoardingHouse
from app.models.user import User
from fastapi import HTTPException, status

def create_booking(db: Session, tenant_id: int, booking_data):
    # Get house details
    house = db.query(BoardingHouse).filter(BoardingHouse.id == booking_data.boarding_house_id).first()
    if not house:
        raise HTTPException(status_code=404, detail="Boarding house not found")
    
    if not house.is_available:
        raise HTTPException(status_code=400, detail="House is not available for booking")
    
    # Calculate total price
    days = (booking_data.check_out_date - booking_data.check_in_date).days
    if days <= 0:
        raise HTTPException(status_code=400, detail="Check-out date must be after check-in date")
    
    total_price = house.price * days
    
    # Check for overlapping bookings
    existing_bookings = db.query(Booking).filter(
        Booking.boarding_house_id == booking_data.boarding_house_id,
        Booking.status.in_(['pending', 'confirmed']),
        or_(
            and_(Booking.check_in_date <= booking_data.check_in_date, Booking.check_out_date > booking_data.check_in_date),
            and_(Booking.check_in_date < booking_data.check_out_date, Booking.check_out_date >= booking_data.check_out_date),
            and_(Booking.check_in_date >= booking_data.check_in_date, Booking.check_out_date <= booking_data.check_out_date)
        )
    ).first()
    
    if existing_bookings:
        raise HTTPException(status_code=400, detail="These dates are not available")
    
    # Create booking
    new_booking = Booking(
        tenant_id=tenant_id,
        landlord_id=house.owner_id,
        boarding_house_id=booking_data.boarding_house_id,
        check_in_date=booking_data.check_in_date,
        check_out_date=booking_data.check_out_date,
        total_price=total_price,
        number_of_guests=booking_data.number_of_guests,
        special_requests=booking_data.special_requests,
        status="pending"
    )
    
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    
    # Create notification for landlord
    notification = Notification(
        user_id=house.owner_id,
        booking_id=new_booking.id,
        title="New Booking Request",
        message=f"New booking request for {house.name} from {booking_data.check_in_date} to {booking_data.check_out_date}"
    )
    db.add(notification)
    db.commit()
    
    return new_booking

def get_my_bookings(db: Session, user_id: int, role: str):
    if role == "tenant":
        bookings = db.query(Booking).filter(Booking.tenant_id == user_id).order_by(Booking.created_at.desc()).all()
    else:
        bookings = db.query(Booking).filter(Booking.landlord_id == user_id).order_by(Booking.created_at.desc()).all()
    
    result = []
    for booking in bookings:
        house = db.query(BoardingHouse).filter(BoardingHouse.id == booking.boarding_house_id).first()
        result.append({
            "id": booking.id,
            "house_name": house.name if house else "Unknown",
            "check_in_date": booking.check_in_date,
            "check_out_date": booking.check_out_date,
            "total_price": float(booking.total_price),
            "number_of_guests": booking.number_of_guests,
            "status": booking.status,
            "special_requests": booking.special_requests,
            "created_at": booking.created_at
        })
    
    return result

def update_booking_status(db: Session, booking_id: int, user_id: int, role: str, new_status: str):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Check permissions
    if role == "landlord" and booking.landlord_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    if role == "tenant" and booking.tenant_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    old_status = booking.status
    booking.status = new_status
    booking.updated_at = datetime.now()
    db.commit()
    
    # Create notification for the other party
    notification_user_id = booking.tenant_id if role == "landlord" else booking.landlord_id
    notification = Notification(
        user_id=notification_user_id,
        booking_id=booking_id,
        title=f"Booking {new_status.capitalize()}",
        message=f"Your booking has been {new_status} by the {role}"
    )
    db.add(notification)
    db.commit()
    
    return booking

def get_booking_dates(db: Session, house_id: int):
    bookings = db.query(Booking).filter(
        Booking.boarding_house_id == house_id,
        Booking.status.in_(['pending', 'confirmed'])
    ).all()
    
    return [
        {
            "start": b.check_in_date.isoformat(),
            "end": b.check_out_date.isoformat(),
            "status": b.status
        }
        for b in bookings
    ]

def get_notifications(db: Session, user_id: int):
    notifications = db.query(Notification).filter(
        Notification.user_id == user_id
    ).order_by(Notification.created_at.desc()).all()
    
    return [
        {
            "id": n.id,
            "booking_id": n.booking_id,
            "title": n.title,
            "message": n.message,
            "is_read": n.is_read,
            "created_at": n.created_at
        }
        for n in notifications
    ]

def mark_notification_read(db: Session, notification_id: int, user_id: int):
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == user_id
    ).first()
    
    if notification:
        notification.is_read = True
        db.commit()
    
    return {"message": "Marked as read"}