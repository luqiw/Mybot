import os
import hmac
import requests
from fastapi import FastAPI, Request, HTTPException

app = FastAPI()

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
WEBHOOK_URL = "https://swaanibot.onrender.com/telegram/webhook"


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
    print("Webhook registered:", response.json())


@app.get("/")
def home():
    return {"status": "SwaaniBot is running"}


@app.post("/telegram/webhook")
async def telegram_webhook(request: Request):
    secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token", ""
    )

    if not WEBHOOK_SECRET or not hmac.compare_digest(
        secret, WEBHOOK_SECRET
    ):
        raise HTTPException(status_code=403)

    update = await request.json()
    message = update.get("message", {})

    if message.get("text", "").startswith("/start"):
        user = message.get("from", {})
        print("Telegram user:", user.get("id"))

    return {"ok": True}
