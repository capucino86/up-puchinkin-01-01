from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator, field_serializer

Status = Literal["pending", "in_progress", "completed"]
Priority = Literal["low", "medium", "high"]
class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    status: Status = "pending"
    priority: Priority = "medium"
    due_date: date | None = None
    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v):
        if not v.strip(): raise ValueError("Название не может быть пустым")
        return v.strip()

class TaskPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    status: Status | None = None
    priority: Priority | None = None
    due_date: date | None = None
    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v):
        if v is not None and not v.strip(): raise ValueError("Название не может быть пустым")
        return v.strip() if v is not None else v
    @model_validator(mode="after")
    def check_patch(self):
        if not self.model_fields_set: raise ValueError("PATCH не может быть пустым")
        for field in ("title", "status", "priority"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле {field} не может быть null")
        return self

class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    title: str
    description: str | None
    status: str
    priority: str
    due_date: date | None
    created_at: datetime
    updated_at: datetime
    @field_serializer("created_at", "updated_at")
    def serialize_utc(self, value: datetime):
        from datetime import timezone
        if value.tzinfo is None: value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int
    limit: int
    offset: int
