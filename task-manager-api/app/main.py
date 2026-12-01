from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.database import Base, engine
from app.users import models as user_models
from app.auth import models as auth_models
from app.tasks import models as task_models
from app.users.router import router as users_router
from app.auth.router import router as auth_router
from app.tasks.router import router as tasks_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title="Менеджер управления задачами", version="1.0.0",
              description="REST API для регистрации пользователей и управления личными задачами.", lifespan=lifespan)

@app.get("/api/health", tags=["system"])
def health():
    return {"status": "ok"}

app.include_router(users_router)
app.include_router(auth_router)
app.include_router(tasks_router)
