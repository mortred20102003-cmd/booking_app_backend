from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.message import Message
from app.models.user import User
from app.models.boarding_house import BoardingHouse
from fastapi import HTTPException, status

def send_message(db: Session, sender_id: int, receiver_id: int, boarding_house_id: int, message: str):
    # Check if users exist
    sender = db.query(User).filter(User.id == sender_id).first()
    receiver = db.query(User).filter(User.id == receiver_id).first()
    
    if not sender or not receiver:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if boarding house exists
    house = db.query(BoardingHouse).filter(BoardingHouse.id == boarding_house_id).first()
    if not house:
        raise HTTPException(status_code=404, detail="Boarding house not found")
    
    new_message = Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        boarding_house_id=boarding_house_id,
        message=message
    )
    
    db.add(new_message)
    db.commit()
    db.refresh(new_message)
    
    return {
        "id": new_message.id,
        "sender_id": new_message.sender_id,
        "receiver_id": new_message.receiver_id,
        "message": new_message.message,
        "created_at": new_message.created_at
    }

def get_conversation(db: Session, user_id: int, other_user_id: int, house_id: int):
    messages = db.query(Message).filter(
        ((Message.sender_id == user_id) & (Message.receiver_id == other_user_id)) |
        ((Message.sender_id == other_user_id) & (Message.receiver_id == user_id)),
        Message.boarding_house_id == house_id
    ).order_by(Message.created_at).all()
    
    # Mark messages as read
    for msg in messages:
        if msg.receiver_id == user_id and not msg.is_read:
            msg.is_read = True
    
    db.commit()
    
    return [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "message": m.message,
            "created_at": m.created_at,
            "is_read": m.is_read
        }
        for m in messages
    ]

def get_user_conversations(db: Session, user_id: int):
    # Get all unique conversations for a user
    conversations = db.query(Message).filter(
        (Message.sender_id == user_id) | (Message.receiver_id == user_id)
    ).order_by(desc(Message.created_at)).all()
    
    unique_conversations = {}
    for msg in conversations:
        other_id = msg.receiver_id if msg.sender_id == user_id else msg.sender_id
        house_id = msg.boarding_house_id
        
        key = f"{other_id}_{house_id}"
        if key not in unique_conversations:
            other_user = db.query(User).filter(User.id == other_id).first()
            house = db.query(BoardingHouse).filter(BoardingHouse.id == house_id).first()
            
            unique_conversations[key] = {
                "other_user_id": other_id,
                "other_user_name": other_user.name if other_user else "Unknown",
                "other_user_email": other_user.email if other_user else "Unknown",
                "boarding_house_id": house_id,
                "boarding_house_name": house.name if house else "Unknown",
                "last_message": msg.message,
                "last_message_time": msg.created_at,
                "unread_count": db.query(Message).filter(
                    Message.sender_id == other_id,
                    Message.receiver_id == user_id,
                    Message.is_read == False
                ).count()
            }
    
    return list(unique_conversations.values())

def update_user_contact(db: Session, user_id: int, phone_number: str = None, contact_email: str = None):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if phone_number is not None:
        user.phone_number = phone_number
    if contact_email is not None:
        user.contact_email = contact_email
    
    db.commit()
    db.refresh(user)
    
    return {
        "phone_number": user.phone_number,
        "contact_email": user.contact_email
    }

def get_user_contact(db: Session, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return None
    
    return {
        "phone_number": user.phone_number,
        "contact_email": user.contact_email
    }