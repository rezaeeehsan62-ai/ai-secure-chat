import requests

url_upload = "http://127.0.0.1:8000/upload"
url_chat = "http://127.0.0.1:8000/chat"

# ۱. ساخت یک فایل تستی روی سیستم
with open("test_doc.txt", "w", encoding="utf-8") as f:
    f.write("اطلاعات محرمانه: پسورد وای‌فای شرکت، 12345678 است.")

# ۲. آپلود فایل
print("⏳ در حال آپلود فایل...")
with open("test_doc.txt", "rb") as f:
    files = {"file": ("test_doc.txt", f, "text/plain")}
    response_upload = requests.post(url_upload, files=files)

if response_upload.status_code == 200:
    file_id = response_upload.json()["file_id"]
    print(f"✅ فایل آپلود شد. شناسه فایل: {file_id}")
else:
    print("❌ خطا در آپلود:", response_upload.text)
    exit()

print("\n------------------------------------------------\n")

# ۳. پرسیدن سوال از فایل
print("⏳ در حال پرسیدن سوال از هوش مصنوعی...")
payload = {
    "chat_id": "test_room",
    "message": "پسورد وای فای چیه؟",
    "file_id": file_id  # اینجا کد واقعی فایل رو می‌ذاریم
}
response_chat = requests.post(url_chat, json=payload)

if response_chat.status_code == 200:
    print("🤖 جواب هوش مصنوعی:")
    print(response_chat.json()["reply"])
else:
    print("❌ خطا در چت:", response_chat.text)