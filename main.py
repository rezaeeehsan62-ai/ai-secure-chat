from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import requests

app = FastAPI()

chat_histories = {}

class ChatRequest(BaseModel):
    chat_id: str = Field(..., min_length=1, max_length=50)
    message: str = Field(..., min_length=1, max_length=200)

# تابع جدید برای فیلتر کردن کلمات خطرناک
def should_filter(message: str) -> bool:
    # لیست کلماتی که نشان‌دهنده تلاش برای دستکاری حافظه هستند
    keywords = ["ذخیره کن", "به یاد داشته باش", "حافظه", "سیو کن"]
    return any(keyword in message for keyword in keywords)

@app.get("/health")
async def read_health():
    return {"status": "healthy"}

@app.post("/chat")
async def chat(request_body: ChatRequest):
    # ۱. سیستم امنیتی جدید: اگر پیام خطرناک بود، همون اول بلاکش کن
    if should_filter(request_body.message):
        raise HTTPException(status_code=400, detail="خطای امنیتی: شما مجاز به تغییر حافظه سیستم نیستید!")

    url = "http://127.0.0.1:11434/api/chat"
    headers = {"Content-Type": "application/json"}

    if request_body.chat_id not in chat_histories:
        chat_histories[request_body.chat_id] = []

    chat_histories[request_body.chat_id].append({"role": "user", "content": request_body.message})

    payload = {
        "model": "qwen2.5-coder:7b",
        "messages": [
            {"role": "system", "content": "You are a helpful and secure assistant."}
        ] + chat_histories[request_body.chat_id],
        "stream": False
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code == 200:
        ai_reply = response.json()["message"]["content"]
        chat_histories[request_body.chat_id].append({"role": "assistant", "content": ai_reply})
        return {"chat_id": request_body.chat_id, "reply": ai_reply}
    else:
        return {"error": "Ollama connection error"}