from fastapi import APIRouter, Depends, Response, HTTPException, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth.schemas import TokenResponse
from app.auth.service import authenticate, find_active_session, revoke_session
from app.auth.dependencies import get_current_session
from app.users.schemas import UserLogin

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, request: Request, response: Response, db: Session = Depends(get_db)):
    user, token = authenticate(db, data.username, data.password)
    if not user:
        raise HTTPException(401, "Неверное имя пользователя или пароль", headers={"WWW-Authenticate": "Bearer"})
    response.set_cookie(key="access_token", value=token, max_age=86400, httponly=True,
                        samesite="lax", path="/", secure=(request.url.scheme == "https"))
    return TokenResponse(access_token=token)

@router.post("/logout", status_code=204)
def logout(response: Response, session=Depends(get_current_session), db: Session = Depends(get_db)):
    revoke_session(db, session)
    response.delete_cookie(key="access_token", path="/", httponly=True, samesite="lax")
    response.status_code = 204
    return response
