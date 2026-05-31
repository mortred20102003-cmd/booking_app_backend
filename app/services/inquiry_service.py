from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from fastapi import HTTPException, status

from app.models.inquiry import Inquiry
from app.schemas.inquiry_schema import InquiryCreate

from app.models.boarding_house import BoardingHouse

def create_inquiry(db: Session, data: InquiryCreate, user_id: int):
    inquiry = Inquiry(
        user_id=user_id,
        boarding_house_id=data.boarding_house_id,
        message=data.message
    )

    db.add(inquiry)

    try:
        db.commit()
        db.refresh(inquiry)
        return inquiry

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already sent an inquiry for this boarding house"
        )


# ✅ Tenant: view their own inquiries
def get_my_inquiries(db: Session, user_id: int):
    return db.query(Inquiry).filter(
        Inquiry.user_id == user_id
    ).all()


# ✅ Landlord: view inquiries for a boarding house

def get_inquiries_by_house(
    db: Session,
    boarding_house_id: int,
    current_user_id: int
):
    # 1️⃣ Get boarding house
    house = db.query(BoardingHouse).filter(
        BoardingHouse.id == boarding_house_id
    ).first()

    if not house:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Boarding house not found"
        )

    # 2️⃣ Ownership check
    if house.owner_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to view these inquiries"
        )

    # 3️⃣ Return inquiries
    return db.query(Inquiry).filter(
        Inquiry.boarding_house_id == boarding_house_id
    ).all()

from app.models.boarding_house import BoardingHouse
from fastapi import HTTPException, status

def reply_to_inquiry(
    db: Session,
    inquiry_id: int,
    current_user_id: int
):
    inquiry = db.query(Inquiry).filter(
        Inquiry.id == inquiry_id
    ).first()

    if not inquiry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inquiry not found"
        )

    # ✅ Ownership check
    house = db.query(BoardingHouse).filter(
        BoardingHouse.id == inquiry.boarding_house_id
    ).first()

    if house.owner_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to reply to this inquiry"
        )

    inquiry.status = "replied"
    db.commit()
    db.refresh(inquiry)

    return inquiry


def close_inquiry(
    db: Session,
    inquiry_id: int,
    current_user_id: int
):
    inquiry = db.query(Inquiry).filter(
        Inquiry.id == inquiry_id
    ).first()

    if not inquiry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inquiry not found"
        )

    house = db.query(BoardingHouse).filter(
        BoardingHouse.id == inquiry.boarding_house_id
    ).first()

    if house.owner_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to close this inquiry"
        )

    inquiry.status = "closed"
    db.commit()
    db.refresh(inquiry)

    return inquiry


def get_owner_inquiries(db: Session, owner_id: int):
    # 1️⃣ Get all boarding houses owned by the user
    houses = db.query(BoardingHouse.id).filter(
        BoardingHouse.owner_id == owner_id
    ).all()

    house_ids = [house.id for house in houses]

    # 2️⃣ If owner has no houses, return empty list
    if not house_ids:
        return []

    # 3️⃣ Get all inquiries for those houses
    return db.query(Inquiry).filter(
        Inquiry.boarding_house_id.in_(house_ids)
    ).all()
