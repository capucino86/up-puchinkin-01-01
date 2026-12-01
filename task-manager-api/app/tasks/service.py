from sqlalchemy import select, func
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.tasks.models import Task
from app.tasks.schemas import TaskCreate, TaskPatch
from app.users.models import utc_now

def create_task(db: Session, user_id: int, data: TaskCreate):
    now = utc_now()
    task = Task(user_id=user_id, **data.model_dump(), created_at=now, updated_at=now)
    db.add(task); db.commit(); db.refresh(task)
    return task

def get_owned_task(db: Session, user_id: int, task_id: int):
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user_id))
    if not task: raise HTTPException(404, "Задача не найдена")
    return task

def list_tasks(db: Session, user_id: int, status=None, priority=None, search=None, limit=20, offset=0):
    stmt = select(Task).where(Task.user_id == user_id)
    count_stmt = select(func.count()).select_from(Task).where(Task.user_id == user_id)
    if status is not None:
        stmt = stmt.where(Task.status == status); count_stmt = count_stmt.where(Task.status == status)
    if priority is not None:
        stmt = stmt.where(Task.priority == priority); count_stmt = count_stmt.where(Task.priority == priority)
    if search is not None:
        stmt = stmt.where(Task.title.contains(search)); count_stmt = count_stmt.where(Task.title.contains(search))
    total = db.scalar(count_stmt) or 0
    items = db.scalars(stmt.order_by(Task.id.desc()).limit(limit).offset(offset)).all()
    return {"items": items, "total": total, "limit": limit, "offset": offset}

def update_task(db: Session, task: Task, data: TaskPatch):
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(task, key, value)
    task.updated_at = utc_now()
    db.commit(); db.refresh(task)
    return task

def delete_task(db: Session, task: Task):
    db.delete(task); db.commit()
