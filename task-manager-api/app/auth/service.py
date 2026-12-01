import hashlib, secrets
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.auth.models import AuthSession
from app.users.models import User
from app.users.service import get_by_username, verify_password

SESSION_SECONDS = 86400
def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)
def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
def authenticate(db: Session, username: str, password: str):
    user = get_by_username(db, username)
    if not user or not verify_password(password, user.password_hash):
        return None, None
    token = secrets.token_urlsafe(32)
    now = utc_now()
    session = AuthSession(user_id=user.id, token_hash=token_digest(token), created_at=now,
                          expires_at=now + timedelta(seconds=SESSION_SECONDS))
    db.add(session); db.commit()
    return user, token
def find_active_session(db: Session, token: str):
    session = db.scalar(select(AuthSession).where(AuthSession.token_hash == token_digest(token)))
    if not session:
        return None
    if session.expires_at <= utc_now():
        db.delete(session); db.commit()
        return None
    return session
def revoke_session(db: Session, session: AuthSession):
    db.delete(session); db.commit()
