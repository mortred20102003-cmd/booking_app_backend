import requests
from fastapi import HTTPException, status
from app.core.config import settings

def verify_token(token: str):
    """Verify Supabase JWT token and return user data"""
    url = f"{settings.SUPABASE_URL}/auth/v1/user"
    headers = {
        "Authorization": f"Bearer {token}",
        "apikey": settings.SUPABASE_ANON_KEY
    }
    
    response = requests.get(url, headers=headers)
    
    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
    
    user_data = response.json()
    
    # Add email_verified field (derived from email_confirmed_at)
    user_data["email_verified"] = user_data.get("email_confirmed_at") is not None
    
    return user_data

def sign_up_user(email: str, password: str):
    """Sign up a new user with Supabase (sends verification email)"""
    url = f"{settings.SUPABASE_URL}/auth/v1/signup"
    headers = {
        "apikey": settings.SUPABASE_ANON_KEY,
        "Content-Type": "application/json"
    }
    data = {
        "email": email,
        "password": password
    }
    
    try:
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            return response.json().get("user")
        else:
            print(f"Signup error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Supabase signup error: {e}")
        return None

def sign_in_user(email: str, password: str):
    """Sign in user with Supabase"""
    url = f"{settings.SUPABASE_URL}/auth/v1/token?grant_type=password"
    headers = {
        "apikey": settings.SUPABASE_ANON_KEY,
        "Content-Type": "application/json"
    }
    data = {
        "email": email,
        "password": password
    }
    
    try:
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Login error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Supabase login error: {e}")
        return None