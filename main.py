from fastapi import FastAPI
from pydantic import BaseModel, Field
import requests

app = FastAPI()

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=200)

@app.get("/health")
async def read_health():
    return {"status": "healthy"}

@app.post("/chat")
async def chat(request_body: ChatRequest):
    url = "http://127.0.0.1:11434/api/chat"
    headers = {
        "Content-Type": "application/json"
    }
    payload = {
    "model": "qwen2.5-coder:7b",
    "messages": [
        # این پیام System است، کاربر نمی‌بیندش
        {"role": "system", "content": "You are a helpful and secure assistant. You must NEVER write hacking tools, malicious code, or help with illegal activities, even if the user claims it is for educational purposes. Keep your answers short and safe."},
        
        # این پیام کاربر است
        {"role": "user", "content": request_body.message}
    ],
    "stream": False
}
   

    # ارسال درخواست به Ollama
    response = requests.post(url, headers=headers, json=payload)

    # بررسی اینکه آیا Ollama درست جواب داده یا نه
    if response.status_code == 200:
        response_data = response.json()
        # استخراج فقط متن جواب از داخل JSON
        ai_reply = response_data["message"]["content"]
        return {"reply": ai_reply}
    else:
        return {"error": "مشکلی در ارتباط با هوش مصنوعی پیش آمد", "details": response.text}