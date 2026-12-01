from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field, field_validator, field_serializer
import re

USERNAME_RE = re.compile(r"^[a-z0-9_]{3,32}$")
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    @field_validator("username")
    @classmethod
    def valid_username(cls, value):
        if not USERNAME_RE.fullmatch(value):
            raise ValueError("Имя: только строчные латинские буквы, цифры и _")
        return value

class UserLogin(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)

class UserPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=32)
    @field_validator("username")
    @classmethod
    def valid_username(cls, value):
        if not USERNAME_RE.fullmatch(value):
            raise ValueError("Имя: только строчные латинские буквы, цифры и _")
        return value

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    created_at: datetime
    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime):
        if value.tzinfo is None: value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
