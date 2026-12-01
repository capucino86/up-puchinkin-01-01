from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, APIKeyCookie
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth.service import find_active_session

bearer_scheme = HTTPBearer(auto_error=False, scheme_name="BearerAuth")
cookie_scheme = APIKeyCookie(name="access_token", auto_error=False, scheme_name="CookieAuth")

def unauthorized():
    return HTTPException(status_code=401, detail="Требуется действующая авторизация", headers={"WWW-Authenticate": "Bearer"})

def get_current_session(request: Request, db: Session = Depends(get_db),
                        bearer=Depends(bearer_scheme), cookie_token=Depends(cookie_scheme)):
    # Authorization имеет приоритет даже тогда, когда заголовок ошибочный.
    auth_header = request.headers.get("Authorization")
    if auth_header is not None:
        if not auth_header.startswith("Bearer ") or not auth_header[7:].strip():
            raise unauthorized()
        token = auth_header[7:].strip()
    else:
        token = cookie_token
    if not token:
        raise unauthorized()
    session = find_active_session(db, token)
    if not session:
        raise unauthorized()
    return session

def get_current_user(session=Depends(get_current_session)):
    return session.user
