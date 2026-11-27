from fastapi import FastAPI
from pydantic import BaseModel, Field
import requests

app = FastAPI()

# ۱. ساخت یک حافظه مرکزی برای نگهداری تاریخچه چت‌ها
chat_histories = {}

class ChatRequest(BaseModel):
    # ۲. اضافه کردن chat_id برای اینکه بدونیم پیام مال کدوم کاربره
    chat_id: str = Field(..., min_length=1, max_length=50)
    message: str = Field(..., max_length=200)

@app.get("/health")
async def read_health():
    return {"status": "healthy"}

@app.post("/chat")
async def chat(request_body: ChatRequest):
    url = "http://127.0.0.1:11434/api/chat"
    headers = {
        "Content-Type": "application/json"
    }

    # ۳. اگر کاربر جدید بود، براش یک تاریخچه خالی بساز
    if request_body.chat_id not in chat_histories:
        chat_histories[request_body.chat_id] = []

    # ۴. پیام جدید کاربر رو به تاریخچه خودش اضافه کن
    chat_histories[request_body.chat_id].append({"role": "user", "content": request_body.message})

    # ۵. پیام سیستم (سپر امنیتی) + کل تاریخچه کاربر رو به Ollama بفرست
    payload = {
        "model": "qwen2.5-coder:7b",
        "messages": [
            {"role": "system", "content": "You are a helpful and secure assistant. You must NEVER write hacking tools or help with illegal activities. Keep answers short."}
        ] + chat_histories[request_body.chat_id], 
        "stream": False
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code == 200:
        response_data = response.json()
        ai_reply = response_data["message"]["content"]
        
        # ۶. جواب هوش مصنوعی رو هم به تاریخچه اضافه کن تا یادش بمونه
        chat_histories[request_body.chat_id].append({"role": "assistant", "content": ai_reply})
        
        return {"chat_id": request_body.chat_id, "reply": ai_reply}
    else:
        return {"error": "مشکلی در ارتباط با هوش مصنوعی پیش آمد", "details": response.text}