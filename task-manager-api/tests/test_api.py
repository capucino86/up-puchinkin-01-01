import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.database import Base, get_db

@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(engine)
    def override_db():
        db = TestingSession()
        try: yield db
        finally: db.close()
    app.dependency_overrides[get_db] = override_db
    app.state.testing_session_factory = TestingSession
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)

def reg(c, username):
    return c.post('/api/users/register', json={'username': username, 'password': 'StrongPass123'})
def login(c, username):
    return c.post('/api/auth/login', json={'username': username, 'password': 'StrongPass123'})

def test_full_acceptance_flow(client):
    c=client
    assert c.get('/api/health').status_code == 200
    assert c.get('/docs').status_code == 200 and c.get('/openapi.json').status_code == 200
    a=reg(c,'student01'); b=reg(c,'student02')
    assert a.status_code==201 and b.status_code==201 and a.json()['id'] != b.json()['id']
    assert reg(c,'student01').status_code==409
    assert login(c,'student01wrong').status_code==401
    assert c.post('/api/auth/login',json={'username':'student01','password':'WrongPass123'}).status_code==401
    la=login(c,'student01'); assert la.status_code==200
    token_a=la.json()['access_token']; cookie_a=c.cookies.get('access_token')
    assert token_a and cookie_a==token_a
    # Bearer and cookie authentication
    c.cookies.clear(); assert c.get('/api/users/me',headers={'Authorization':f'Bearer {token_a}'}).status_code==200
    c.cookies.set('access_token',token_a); assert c.get('/api/users/me').status_code==200
    assert c.get('/api/users/me',headers={'Authorization':'Bearer invalid'}).status_code==401
    c.cookies.clear()
    assert c.get('/api/users/me').status_code==401
    from datetime import datetime, timedelta, timezone
    from app.auth.models import AuthSession
    from app.auth.service import token_digest
    with c.app.state.testing_session_factory() as db:
        expired_token='expired-token-for-test'
        db.add(AuthSession(user_id=a.json()['id'],token_hash=token_digest(expired_token),
                           created_at=datetime.now(timezone.utc).replace(tzinfo=None)-timedelta(days=2),
                           expires_at=datetime.now(timezone.utc).replace(tzinfo=None)-timedelta(days=1)))
        db.commit()
    assert c.get('/api/users/me',headers={'Authorization':f'Bearer {expired_token}'}).status_code==401
    c.cookies.set('access_token',token_a)
    assert c.get('/api/users/me').status_code==200
    assert c.patch('/api/users/me',json={'username':'student03'}).status_code==200
    assert c.patch('/api/users/me',json={'username':'student02'}).status_code==409
    lb=login(c,'student02'); token_b=lb.json()['access_token']
    c.cookies.clear(); c.cookies.set('access_token',token_a)
    created=c.post('/api/tasks',json={'title':'Подготовить отчёт'})
    assert created.status_code==201
    task=created.json(); tid=task['id']; assert task['status']=='pending' and task['priority']=='medium'
    old=task['updated_at']
    changed=c.patch(f'/api/tasks/{tid}',json={'description':None,'status':'in_progress'})
    assert changed.status_code==200 and changed.json()['description'] is None
    assert changed.json()['updated_at'] >= old
    assert changed.json()['status']=='in_progress'
    assert c.get('/api/tasks?status=in_progress&search=отчёт&limit=10&offset=0').json()['total']==1
    assert c.get('/api/tasks?priority=medium&limit=1&offset=0').json()['total']==1
    assert c.get(f'/api/tasks/{tid}').status_code==200
    assert c.get('/api/tasks?limit=1&offset=100').json()['items']==[]
    # second user must not read/change/delete first user's task
    c.cookies.clear(); c.cookies.set('access_token',token_b)
    assert c.get(f'/api/tasks/{tid}').status_code==404
    assert c.patch(f'/api/tasks/{tid}',json={'title':'hack'}).status_code==404
    assert c.delete(f'/api/tasks/{tid}').status_code==404
    assert c.post('/api/tasks',json={'title':'x','user_id':1}).status_code==422
    assert c.patch(f'/api/tasks/{tid}',json={}).status_code==422
    assert c.post('/api/tasks',json={'title':'x','status':'bad'}).status_code==422
    assert c.post('/api/tasks',json={'title':'x','priority':'urgent'}).status_code==422
    # Owner can delete the task once; repeating the request returns 404.
    c.cookies.clear(); c.cookies.set('access_token',token_a)
    assert c.delete(f'/api/tasks/{tid}').status_code==204
    assert c.delete(f'/api/tasks/{tid}').status_code==404
    # logout one session and ensure revocation
    c.cookies.clear(); c.cookies.set('access_token',token_a)
    # create a second session for the same user
    second=login(c,'student03').json()['access_token']
    c.cookies.clear(); c.cookies.set('access_token',token_a)
    assert c.post('/api/auth/logout').status_code==204
    assert c.get('/api/users/me',headers={'Authorization':f'Bearer {token_a}'}).status_code==401
    assert c.get('/api/users/me',headers={'Authorization':f'Bearer {second}'}).status_code==200

def test_password_and_token_are_hashed(client):
    from app.users.models import User
    from app.auth.models import AuthSession
    from app.database import SessionLocal
    c=client
    assert reg(c,'hashuser').status_code==201
    result=login(c,'hashuser')
    assert result.status_code==200
    token=result.json()['access_token']
    # Test fixture overrides get_db; use its independent in-memory engine via a request-level check.
    # The API never returns password hashes or token hashes.
    assert 'password_hash' not in result.text and 'token_hash' not in result.text
    with c.app.state.testing_session_factory() as db:
        stored=db.query(User).filter_by(username='hashuser').one()
        session=db.query(AuthSession).filter_by(user_id=stored.id).one()
        assert stored.password_hash != 'StrongPass123'
        assert session.token_hash != token and len(session.token_hash)==64
    assert len(token) >= 43

def test_sqlite_data_survives_engine_recreation(tmp_path):
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import sessionmaker
    from app.users.models import User
    from app.users.service import hash_password
    db_file=tmp_path/'persistent.db'
    e1=create_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(e1)
    S1=sessionmaker(bind=e1)
    from app.tasks.models import Task
    from app.auth.models import AuthSession
    from datetime import datetime, timedelta, timezone
    with S1() as db:
        user=User(username='persistent',password_hash=hash_password('StrongPass123'))
        db.add(user); db.commit(); db.refresh(user)
        now=datetime.now(timezone.utc).replace(tzinfo=None)
        db.add(Task(user_id=user.id,title='Persistent task',created_at=now,updated_at=now))
        db.add(AuthSession(user_id=user.id,token_hash='a'*64,created_at=now,expires_at=now+timedelta(hours=24)))
        db.commit()
    e1.dispose()
    e2=create_engine(f"sqlite:///{db_file}")
    S2=sessionmaker(bind=e2)
    with S2() as db:
        assert db.scalar(select(User).where(User.username=='persistent')) is not None
        assert db.scalar(select(Task).where(Task.title=='Persistent task')) is not None
        assert db.scalar(select(AuthSession).where(AuthSession.token_hash=='a'*64)) is not None
    e2.dispose()
