import streamlit as st
import requests

st.set_page_config(page_title="چت‌بات امن من", page_icon="🛡️")
st.title("🛡️ چت‌بات امن با هوش مصنوعی محلی")
st.write("این یک رابط کاربری ساده برای پروژه امنیتی شماست.")

# بخش آپلود فایل
uploaded_file = st.file_uploader("یک فایل متنی (TXT) یا PDF آپلود کنید تا هوش مصنوعی بر اساس آن جواب دهد", type=["txt", "pdf"])

if uploaded_file is not None:
    if st.button("آپلود فایل به سرور"):
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
        res = requests.post("http://127.0.0.1:8000/upload", files=files)
        if res.status_code == 200:
            file_id = res.json()["file_id"]
            st.success(f"فایل {uploaded_file.name} با موفقیت آپلود شد! (شناسه: {file_id[:8]}...)")
            st.session_state["file_id"] = file_id
        else:
            st.error("خطا در آپلود فایل")

chat_id = "ui_user_1"
user_message = st.chat_input("پیام خود را بنویسید...")

if user_message:
    with st.chat_message("user"):
        st.write(user_message)
    
    payload = {
        "chat_id": chat_id,
        "message": user_message,
        "file_id": st.session_state.get("file_id")
    }
    
    with st.spinner("هوش مصنوعی در حال فکر کردن است..."):
        res = requests.post("http://127.0.0.1:8000/chat", json=payload)
        
    if res.status_code == 200:
        data = res.json()
        if "reply" in data:
            with st.chat_message("assistant"):
                st.write(data["reply"])
        else:
            # این خط حالا جزئیات کامل خطا رو نشون میده
            st.error(f"خطای بک‌اند: {data.get('error', 'خطای ناشناخته')} | جزئیات: {data.get('details', 'بدون جزئیات')}")
    else:
        st.error(f"خطای ارتباط با سرور: کد {res.status_code}")