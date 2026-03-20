from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
import re


class UserCreate(BaseModel):
    """Задание 3.1 — модель для создания пользователя."""
    name: str
    email: EmailStr
    age: Optional[int] = Field(None, gt=0)
    is_subscribed: Optional[bool] = None


class LoginData(BaseModel):
    """Задание 5.1 — данные для входа."""
    username: str
    password: str


class CommonHeaders(BaseModel):
    """Задание 5.5 — модель для извлечения и валидации заголовков."""
    user_agent: str
    accept_language: str

    @field_validator("accept_language")
    @classmethod
    def validate_accept_language(cls, v: str) -> str:
        pattern = re.compile(
            r"^[a-zA-Z*]{1,8}(-[a-zA-Z0-9]{1,8})*(;\s*q=[01](\.\d{1,3})?)?"
            r"(\s*,\s*[a-zA-Z*]{1,8}(-[a-zA-Z0-9]{1,8})*(;\s*q=[01](\.\d{1,3})?)?)*$"
        )
        if not pattern.match(v):
            raise ValueError(
                "Invalid Accept-Language format. "
                "Expected: en-US,en;q=0.9,es;q=0.8"
            )
        return v
