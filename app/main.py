from fastapi import FastAPI
from app.core.database import engine, Base
from app.controllers.auth_controller import router as auth_router
from app.controllers.user_controller import router as user_router
from app.controllers.boarding_house_controller import router as bh_router
from app.models import inquiry, user, boarding_house, review
from app.controllers.review_controller import router as review_router
from app.controllers.inquiry_controller import router as inquiry_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Room Finder API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables
Base.metadata.create_all(bind=engine)


app.include_router(auth_router)  
app.include_router(user_router)
app.include_router(bh_router)
app.include_router(review_router)
app.include_router(inquiry_router)

@app.get("/")
def root():
    return {"message": "Room Finder Backend is running. Have fun!"}