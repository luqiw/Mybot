import os
import hmac
from fastapi import FastAPI, Request, HTTPException

app = FastAPI()

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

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

    text = message.get("text", "")
    user = message.get("from", {})

    if text.startswith("/start"):
        print("Telegram user:", user.get("id"))

    return {"ok": True}
