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
            {"role": "user", "content": request_body.message}
        ],
        "stream": False  # این خط خیلی مهمه!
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