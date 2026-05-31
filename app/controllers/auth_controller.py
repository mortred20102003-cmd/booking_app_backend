from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas.user_schema import UserLogin
from app.services.auth_service import login_user
from app.schemas.user_schema import UserCreate, UserResponse
from app.services.auth_service import create_user
from app.models.user import User
from app.core.database import get_db
from fastapi import APIRouter, Depends
from app.middleware.auth_middleware import get_current_user

# Create routers
router = APIRouter()

@router.get("/users/profile")
def get_profile(current_user = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "email_verified": current_user.email_verified  
    }

@router.post("/auth/register", response_model=UserResponse)
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    new_user = create_user(db, user)
    return new_user

@router.post("/auth/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    result = login_user(db, user.email, user.password)
    if not result:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return result