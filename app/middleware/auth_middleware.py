from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.utils.supabase_auth import verify_token

security = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    
    # Verify token with Supabase
    supabase_user = verify_token(token)
    
    # Extract email and verification status
    email = supabase_user.get("email")
    email_verified = supabase_user.get("email_verified", False)
    
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload"
        )
    
    # Find user in Neon database
    user = db.query(User).filter(User.email == email).first()
    
    if not user:
        # Create user if doesn't exist
        user = User(
            email=email,
            name=supabase_user.get("user_metadata", {}).get("name", email.split('@')[0]),
            password="supabase_auth",
            role="tenant",
            email_verified=email_verified
        )
        db.add(user)
    else:
        # SYNC: Update email_verified from Supabase
        if user.email_verified != email_verified:
            user.email_verified = email_verified
    
    db.commit()
    db.refresh(user)
    
    return user