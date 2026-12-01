from sqlalchemy import select
from sqlalchemy.orm import Session
from app.users.models import User
from app.users.schemas import UserCreate
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError

_password_hasher = PasswordHasher()
def hash_password(password: str) -> str:
    return _password_hasher.hash(password)

def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError):
        return False

def create_user(db: Session, data: UserCreate) -> User:
    user = User(username=data.username, password_hash=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def get_by_username(db: Session, username: str):
    return db.scalar(select(User).where(User.username == username))
