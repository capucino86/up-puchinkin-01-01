from datetime import date
from fastapi import APIRouter, Depends, Query, Response, Path
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth.dependencies import get_current_user
from app.users.models import User
from app.tasks.schemas import TaskCreate, TaskPatch, TaskResponse, TaskListResponse
from app.tasks.service import create_task, get_owned_task, list_tasks, update_task, delete_task
from app.tasks.schemas import Status, Priority

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

@router.post("", response_model=TaskResponse, status_code=201)
def create(data: TaskCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return create_task(db, user.id, data)

@router.get("", response_model=TaskListResponse)
def list_all(status: Status | None = None, priority: Priority | None = None,
             search: str | None = Query(default=None, min_length=1, max_length=150),
             limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0),
             db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if search is not None:
        search = search.strip()
        if not search: from fastapi import HTTPException; raise HTTPException(422, "search не может быть пустым")
    return list_tasks(db, user.id, status, priority, search, limit, offset)

@router.get("/{task_id}", response_model=TaskResponse)
def get_one(task_id: int = Path(gt=0), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return get_owned_task(db, user.id, task_id)

@router.patch("/{task_id}", response_model=TaskResponse)
def patch(task_id: int = Path(gt=0), data: TaskPatch = ..., db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = get_owned_task(db, user.id, task_id)
    return update_task(db, task, data)

@router.delete("/{task_id}", status_code=204)
def delete(task_id: int = Path(gt=0), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = get_owned_task(db, user.id, task_id)
    delete_task(db, task)
    return Response(status_code=204)
