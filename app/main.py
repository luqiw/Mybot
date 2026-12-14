import os
import hmac
import hashlib
import secrets
import requests
from app.models.session import UserSession

from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Request, HTTPException
from sqlalchemy import Column, Integer, String, DateTime

from app.database import Base, engine, SessionLocal
from app.models.user import User

app = FastAPI()

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

WEBHOOK_URL = "https://swaanibot.onrender.com/telegram/webhook"

class AuthRequest(Base):
    __tablename__ = "auth_requests"

    id = Column(Integer, primary_key=True)
    token_hash = Column(String, unique=True)
    expires_at = Column(DateTime)
    telegram_id = Column(String, nullable=True)
    completed = Column(Integer, default=0)


Base.metadata.create_all(bind=engine)


@app.on_event("startup")
def setup_webhook():
    response = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook",
        json={
            "url": WEBHOOK_URL,
            "secret_token": WEBHOOK_SECRET
        },
        timeout=20
    )
    response.raise_for_status()


@app.get("/")
def home():
    return {"status": "SwaaniBot is running"}


@app.post("/auth/create")
def create_auth():
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    db = SessionLocal()

    try:
        auth = AuthRequest(
            token_hash=token_hash,
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None)
            + timedelta(minutes=2)
        )

        db.add(auth)
        db.commit()

        return {
            "token": token,
            "deep_link": f"https://t.me/Swaanibot?start={token}"
        }
    finally:
        db.close()


@app.get("/auth/status/{token}")
def auth_status(token: str):
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    db = SessionLocal()

    try:
        auth = db.query(AuthRequest).filter_by(
            token_hash=token_hash
        ).first()

        if not auth:
            raise HTTPException(404, "Invalid token")

        if auth.expires_at < datetime.now(timezone.utc).replace(tzinfo=None):
            return {"status": "expired"}

        if auth.completed:
            return {"status": "completed"}

        return {"status": "pending"}
    finally:
        db.close()


@app.post("/telegram/webhook")
async def telegram_webhook(request: Request):
    secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token", ""
    )

    if not WEBHOOK_SECRET or not hmac.compare_digest(
        secret, WEBHOOK_SECRET
    ):
        raise HTTPException(403, "Unauthorized")

    update = await request.json()
    message = update.get("message", {})

    text = message.get("text", "")
    telegram_user = message.get("from", {})

    if not text.startswith("/start "):
        return {"ok": True}

    token = text.split(maxsplit=1)[1].strip()

    if not token or len(token) > 128:
        return {"ok": True}

    token_hash = hashlib.sha256(token.encode()).hexdigest()

    db = SessionLocal()

    try:
        auth = db.query(AuthRequest).filter_by(
            token_hash=token_hash
        ).with_for_update().first()

        if not auth or auth.completed:
            return {"ok": True}

        now = datetime.now(timezone.utc).replace(tzinfo=None)

        if auth.expires_at < now:
            return {"ok": True}

        user_id = str(telegram_user.get("id"))

        if user_id == "None":
            return {"ok": True}

        user = db.query(User).filter_by(
            telegram_id=user_id
        ).first()

        if not user:
            user = User(
                telegram_id=user_id,
                username=telegram_user.get("username"),
                first_name=telegram_user.get("first_name", ""),
                last_name=telegram_user.get("last_name")
            )
            db.add(user)
        else:
            user.username = telegram_user.get("username")
            user.first_name = telegram_user.get("first_name", "")
            user.last_name = telegram_user.get("last_name")

        auth.telegram_id = user_id
        auth.completed = 1

        db.commit()

        requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={
                "chat_id": user_id,
                "text": "تم توثيق حسابك بنجاح!"
            },
            timeout=10
        )

    finally:
        db.close()

    return {"ok": True}
