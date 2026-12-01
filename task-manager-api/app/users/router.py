from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database import get_db
from app.users.schemas import UserCreate, UserPatch, UserResponse
from app.users.service import create_user, get_by_username
from app.auth.dependencies import get_current_user
from app.users.models import User

router = APIRouter(prefix="/api/users", tags=["users"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)):
    if get_by_username(db, data.username):
        raise HTTPException(409, "Имя пользователя уже занято")
    try:
        return create_user(db, data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Имя пользователя уже занято")

@router.get("/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user)):
    return user

@router.patch("/me", response_model=UserResponse)
def update_me(data: UserPatch, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    existing = get_by_username(db, data.username)
    if existing and existing.id != user.id:
        raise HTTPException(409, "Имя пользователя уже занято")
    user.username = data.username
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Имя пользователя уже занято")
    return user
