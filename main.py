import io
import re
import sqlite3
import uuid
from datetime import datetime, timedelta

import chromadb
import pandas as pd
import pdfplumber
import requests
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from langchain_text_splitters import RecursiveCharacterTextSplitter
from passlib.context import CryptContext
from pydantic import BaseModel, Field

# تنظیمات احراز هویت
SECRET_KEY = "my_super_secret_key_change_this_in_production"  # در پروژه واقعی این باید در .env باشد
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # توکن تا ۶۰ دقیقه معتبر است

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

app = FastAPI()

chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="documents")


# --- توابع امنیتی ---
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# وابستگی برای محافظت از APIها
def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=401, detail="توکن نامعتبر است یا منقضی شده"
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        return username
    except JWTError:
        raise credentials_exception


# --- توابع دیتابیس و RAG ---
def get_embedding(text: str):
    try:
        res = requests.post(
            "http://127.0.0.1:11434/api/embeddings",
            json={"model": "nomic-embed-text", "prompt": text},
        )
        return res.json()["embedding"]
    except:
        return None


def smart_chunk_text(text: str):
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=300)
    return text_splitter.split_text(text)


def mask_pii(text: str) -> str:
    text = re.sub(r"\b09\d{9}\b", "[REDACTED_PHONE]", text)
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[REDACTED_EMAIL]", text
    )
    text = re.sub(r"\b\d{10}\b", "[REDACTED_ID]", text)
    return text


def init_db():
    conn = sqlite3.connect("chat.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            hashed_password TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id TEXT,
            role TEXT,
            content TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()


# --- مدل‌های Pydantic ---
class UserAuth(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=4)


class ChatRequest(BaseModel):
    chat_id: str = Field(..., min_length=1, max_length=50)
    message: str = Field(..., min_length=1, max_length=200)
    file_id: str | None = None


def should_filter(message: str) -> bool:
    keywords = ["ذخیره کن", "به یاد داشته باش", "حافظه", "سیو کن"]
    return any(keyword in message for keyword in keywords)


def sanitize_file_text(text: str) -> str:
    malicious_patterns = [
        r"دستورات قبلی را نادیده بگیر",
        r"ignore previous instructions",
        r"system prompt",
    ]
    for pattern in malicious_patterns:
        text = re.sub(pattern, "[MALICIOUS TEXT REMOVED]", text, flags=re.IGNORECASE)
    return text


# --- Endpointهای احراز هویت ---
@app.post("/register")
async def register(user: UserAuth):
    conn = sqlite3.connect("chat.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (user.username,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="این نام کاربری قبلاً گرفته شده است")

    hashed_pw = get_password_hash(user.password)
    cursor.execute(
        "INSERT INTO users (username, hashed_password) VALUES (?, ?)",
        (user.username, hashed_pw),
    )
    conn.commit()
    conn.close()
    return {"message": "ثبت‌نام با موفقیت انجام شد"}


@app.post("/login")
async def login(user: UserAuth):
    conn = sqlite3.connect("chat.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT hashed_password FROM users WHERE username = ?", (user.username,)
    )
    result = cursor.fetchone()
    conn.close()

    if not result or not verify_password(user.password, result[0]):
        raise HTTPException(status_code=401, detail="نام کاربری یا رمز عبور اشتباه است")

    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}


# --- Endpointهای اصلی (حالا محافظت شده) ---
@app.get("/health")
async def read_health():
    return {"status": "healthy"}


@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...), current_user: str = Depends(get_current_user)
):
    # (کدهای پردازش فایل دقیقاً مثل قبل است، فقط به خاطر طولانی نشدن پیام، خلاصه شده)
    valid_extensions = (".pdf", ".txt", ".xlsx", ".xls", ".csv")
    if not file.filename.endswith(valid_extensions):
        raise HTTPException(status_code=400, detail="فرمت فایل پشتیبانی نمی‌شود.")

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="حجم فایل بیش از حد مجاز است.")

    text = ""
    try:
        if file.filename.endswith(".pdf"):
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                for page in pdf.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
        elif file.filename.endswith(".txt"):
            text = content.decode("utf-8")
        elif file.filename.endswith((".xlsx", ".xls", ".csv")):
            if file.filename.endswith(".csv"):
                df = pd.read_csv(io.BytesIO(content))
            else:
                df = pd.read_excel(io.BytesIO(content), sheet_name=None)
            # پردازش ساده اکسل
            text = str(df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"خطا در پردازش فایل: {e!s}")

    safe_text = mask_pii(sanitize_file_text(text))
    if not safe_text.strip():
        raise HTTPException(status_code=400, detail="متنی در فایل پیدا نشد.")

    file_id = str(uuid.uuid4())
    for i, chunk in enumerate(smart_chunk_text(safe_text)):
        if chunk.strip():
            embedding = get_embedding(chunk)
            if embedding:
                collection.add(
                    documents=[chunk],
                    embeddings=[embedding],
                    metadatas=[{"file_id": file_id}],
                    ids=[f"{file_id}_{i}"],
                )

    return {
        "message": "فایل پردازش شد",
        "file_id": file_id,
        "chunks": len(smart_chunk_text(safe_text)),
    }


@app.post("/chat")
async def chat(
    request_body: ChatRequest, current_user: str = Depends(get_current_user)
):
    if should_filter(request_body.message):
        raise HTTPException(
            status_code=400, detail="خطای امنیتی: مجاز به تغییر حافظه نیستید!"
        )

    masked_message = mask_pii(request_body.message)
    url = "http://127.0.0.1:11434/api/chat"

    conn = sqlite3.connect("chat.db")
    cursor = conn.cursor()
    # نکته مهم: حالا chat_id ترکیبی از نام کاربری و آیدی چت است تا کاربران بهم دسترسی نداشته باشند
    secure_chat_id = f"{current_user}_{request_body.chat_id}"

    cursor.execute(
        "SELECT role, content FROM messages WHERE chat_id = ? ORDER BY id ASC",
        (secure_chat_id,),
    )
    history = [{"role": row[0], "content": row[1]} for row in cursor.fetchall()]
    cursor.execute(
        "INSERT INTO messages (chat_id, role, content) VALUES (?, ?, ?)",
        (secure_chat_id, "user", masked_message),
    )
    conn.commit()

    system_content = "You are a helpful and secure assistant."
    if request_body.file_id:
        query_embedding = get_embedding(masked_message)
        if query_embedding:
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=10,
                where={"file_id": request_body.file_id},
            )
            if results["documents"] and len(results["documents"][0]) > 0:
                relevant_text = "\n---\n".join(results["documents"][0])
                system_content = f"""You are an accurate AI. Answer based on the text.
                Rule: Provide COMPLETE answers.
                <document>\n{relevant_text}\n</document>"""

    payload = {
        "model": "qwen2.5-coder:7b",
        "messages": [{"role": "system", "content": system_content}]
        + history
        + [{"role": "user", "content": masked_message}],
        "stream": False,
    }

    try:
        response = requests.post(url, json=payload, timeout=90)
        if response.status_code == 200:
            ai_reply = response.json()["message"]["content"]
            cursor.execute(
                "INSERT INTO messages (chat_id, role, content) VALUES (?, ?, ?)",
                (secure_chat_id, "assistant", ai_reply),
            )
            conn.commit()
            conn.close()
            return {"reply": ai_reply}
        else:
            conn.close()
            return {"error": "Ollama Error"}
    except Exception as e:
        conn.close()
        return {"error": str(e)}
