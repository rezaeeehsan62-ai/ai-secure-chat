import streamlit as st
import requests

st.set_page_config(page_title="چت‌بات امن من", page_icon="🛡️")
st.title("🛡️ چت‌بات امن با هوش مصنوعی محلی")
st.write("این یک رابط کاربری ساده برای پروژه امنیتی شماست.")

# بخش آپلود فایل
uploaded_file = st.file_uploader("یک فایل متنی (TXT) آپلود کنید تا هوش مصنوعی بر اساس آن جواب دهد", type=["txt"])

file_id = None
if uploaded_file is not None:
    if st.button("آپلود فایل به سرور"):
        # ارسال فایل به API ما
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "text/plain")}
        res = requests.post("http://127.0.0.1:8000/upload", files=files)
        if res.status_code == 200:
            file_id = res.json()["file_id"]
            st.success(f"فایل با موفقیت آپلود شد! (شناسه: {file_id[:8]}...)")
            st.session_state["file_id"] = file_id
        else:
            st.error("خطا در آپلود فایل")

# بخش چت
chat_id = "ui_user_2" # برای سادگی یک آیدی ثابت
user_message = st.chat_input("پیام خود را بنویسید...")

if user_message:
    # نمایش پیام کاربر در صفحه
    with st.chat_message("user"):
        st.write(user_message)
    
    # ارسال پیام به API
    payload = {
        "chat_id": chat_id,
        "message": user_message,
        "file_id": st.session_state.get("file_id")
    }
    
    with st.spinner("هوش مصنوعی در حال فکر کردن است..."):
        res = requests.post("http://127.0.0.1:8000/chat", json=payload)
        
    if res.status_code == 200:
        ai_reply = res.json()["reply"]
        with st.chat_message("assistant"):
            st.write(ai_reply)
    else:
        st.error("خطا در ارتباط با هوش مصنوعی")