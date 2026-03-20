"""
FastAPI КР2 — ТРСП
Задания: 3.1, 3.2, 5.1, 5.2, 5.3, 5.4, 5.5
"""

from fastapi import FastAPI, HTTPException, Response, Request, Cookie, Header
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.exceptions import RequestValidationError
from typing import Optional, Annotated
from itsdangerous import Signer, BadSignature
from datetime import datetime
import uuid
import time

from models import UserCreate, LoginData, CommonHeaders

# ────────────────────────────────────────────────────────────
# App
# ────────────────────────────────────────────────────────────

app = FastAPI(title="ТРСП КР2")
templates = Jinja2Templates(directory="templates")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Возвращаем 400 вместо 422 при ошибках валидации (задание 5.4)."""
    return JSONResponse(status_code=400, content={"detail": exc.errors()})


# ────────────────────────────────────────────────────────────
# Данные
# ────────────────────────────────────────────────────────────

sample_products = [
    {"product_id": 123, "name": "Smartphone", "category": "Electronics", "price": 599.99},
    {"product_id": 456, "name": "Phone Case", "category": "Accessories", "price": 19.99},
    {"product_id": 789, "name": "Iphone", "category": "Electronics", "price": 1299.99},
    {"product_id": 101, "name": "Headphones", "category": "Accessories", "price": 99.99},
    {"product_id": 202, "name": "Smartwatch", "category": "Electronics", "price": 299.99},
]

SECRET_KEY = "super-secret-key-for-kr2"
signer = Signer(SECRET_KEY)

FAKE_USERS = {
    "user123": {
        "password": "password123",
        "name": "Алексей Иванов",
        "email": "user123@example.com",
    },
    "testuser": {
        "password": "testpass",
        "name": "Тестовый Пользователь",
        "email": "test@example.com",
    },
}

# user_id -> {"username": str}
sessions: dict = {}

SESSION_MAX_AGE = 300    # 5 минут
SESSION_RENEW_AFTER = 180  # 3 минуты


# ────────────────────────────────────────────────────────────
# Задание 3.1 — Создание пользователя
# ────────────────────────────────────────────────────────────

@app.post("/create_user")
def create_user(user: UserCreate):
    return user.model_dump()


# ────────────────────────────────────────────────────────────
# Задание 3.2 — Товары
# ────────────────────────────────────────────────────────────

@app.get("/product/{product_id}")
def get_product(product_id: int):
    for product in sample_products:
        if product["product_id"] == product_id:
            return product
    raise HTTPException(status_code=404, detail="Product not found")


@app.get("/products/search")
def search_products(
    keyword: str,
    category: Optional[str] = None,
    limit: int = 10,
):
    results = []
    for product in sample_products:
        if keyword.lower() in product["name"].lower():
            if category is None or product["category"] == category:
                results.append(product)
    return results[:limit]


# ────────────────────────────────────────────────────────────
# Задания 5.1 / 5.2 / 5.3 — Аутентификация на основе cookie
# ────────────────────────────────────────────────────────────

@app.post("/login")
def login(data: LoginData, response: Response):
    user_info = FAKE_USERS.get(data.username)
    if not user_info or user_info["password"] != data.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user_id = str(uuid.uuid4())
    timestamp = int(time.time())

    sessions[user_id] = {"username": data.username}

    # Формат cookie: <user_id>.<timestamp>.<signature>  (задание 5.2 + 5.3)
    payload = f"{user_id}.{timestamp}"
    token = signer.sign(payload).decode()

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=False,
        max_age=SESSION_MAX_AGE,
    )

    return {"message": "Logged in successfully", "user_id": user_id}


@app.get("/user")
def get_user(response: Response, session_token: Optional[str] = Cookie(None)):
    """Задание 5.1 — простая проверка cookie."""
    if not session_token:
        response.status_code = 401
        return {"message": "Unauthorized"}

    try:
        payload = signer.unsign(session_token).decode()
    except BadSignature:
        response.status_code = 401
        return {"message": "Unauthorized"}

    user_id = payload.rsplit(".", 1)[0]
    session = sessions.get(user_id)
    if not session:
        response.status_code = 401
        return {"message": "Unauthorized"}

    username = session["username"]
    user_info = FAKE_USERS[username]
    return {
        "username": username,
        "name": user_info["name"],
        "email": user_info["email"],
    }


@app.get("/profile")
def get_profile(response: Response, session_token: Optional[str] = Cookie(None)):
    """Задания 5.2 + 5.3 — подписанные cookie с динамическим временем жизни."""
    if not session_token:
        response.status_code = 401
        return {"message": "Unauthorized"}

    # Проверка подписи
    try:
        payload = signer.unsign(session_token).decode()
    except BadSignature:
        response.status_code = 401
        return {"message": "Invalid session"}

    # Разбор user_id и timestamp
    try:
        user_id, timestamp_str = payload.rsplit(".", 1)
        timestamp = int(timestamp_str)
    except (ValueError, IndexError):
        response.status_code = 401
        return {"message": "Invalid session"}

    session = sessions.get(user_id)
    if not session:
        response.status_code = 401
        return {"message": "Invalid session"}

    now = int(time.time())
    elapsed = now - timestamp

    # Сессия истекла (>= 5 минут с последней активности)
    if elapsed >= SESSION_MAX_AGE:
        response.status_code = 401
        return {"message": "Session expired"}

    username = session["username"]
    user_info = FAKE_USERS[username]

    result = {
        "user_id": user_id,
        "username": username,
        "name": user_info["name"],
        "email": user_info["email"],
        "session_renewed": False,
    }

    # Продление: >= 3 и < 5 минут → обновляем cookie
    if SESSION_RENEW_AFTER <= elapsed < SESSION_MAX_AGE:
        new_payload = f"{user_id}.{now}"
        new_token = signer.sign(new_payload).decode()
        response.set_cookie(
            key="session_token",
            value=new_token,
            httponly=True,
            secure=False,
            max_age=SESSION_MAX_AGE,
        )
        result["session_renewed"] = True

    return result


@app.post("/logout")
def logout(response: Response):
    response.delete_cookie("session_token")
    return {"message": "Logged out"}


# ────────────────────────────────────────────────────────────
# Задания 5.4 / 5.5 — Заголовки
# ────────────────────────────────────────────────────────────

@app.get("/headers")
def get_headers(headers: Annotated[CommonHeaders, Header()]):
    """Задания 5.4 + 5.5 — извлечение и валидация заголовков через модель."""
    return {
        "User-Agent": headers.user_agent,
        "Accept-Language": headers.accept_language,
    }


@app.get("/info")
def get_info(response: Response, headers: Annotated[CommonHeaders, Header()]):
    """Задание 5.5 — заголовки + серверное время."""
    response.headers["X-Server-Time"] = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": headers.user_agent,
            "Accept-Language": headers.accept_language,
        },
    }


# ────────────────────────────────────────────────────────────
# Фронтенд
# ────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
