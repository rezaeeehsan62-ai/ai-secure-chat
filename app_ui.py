import uuid

import requests
import streamlit as st

# تنظیمات صفحه
st.set_page_config(page_title="چت‌بات امن", page_icon="🛡️", layout="wide")

# کاستوم کردن ظاهر با CSS
st.markdown(
    """
    <style>
    .stChatFloatingInputContainer { bottom: 20px; }
    .stChatMessage { padding: 10px; border-radius: 10px; }
    </style>
""",
    unsafe_allow_html=True,
)

st.title("🛡️ چت‌بات امن و هوشمند")

# --- تنظیمات اولیه در حافظه Streamlit ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "chat_id" not in st.session_state:
    st.session_state.chat_id = str(uuid.uuid4())
if "file_id" not in st.session_state:
    st.session_state.file_id = None
if "file_name" not in st.session_state:
    st.session_state.file_name = None

# --- سایدبار برای آپلود فایل و تنظیمات ---
with st.sidebar:
    st.header("📂 مدیریت فایل‌ها")
    st.write("فایل خود را آپلود کنید تا هوش مصنوعی بر اساس آن جواب دهد.")

    uploaded_file = st.file_uploader(
        "انتخاب فایل (TXT, PDF, Excel, CSV)", type=["txt", "pdf", "xlsx", "xls", "csv"]
    )

    if uploaded_file is not None:
        if st.button("آپلود به سرور", use_container_width=True):
            with st.spinner("در حال پردازش فایل..."):
                files = {
                    "file": (
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                        uploaded_file.type,
                    )
                }
                try:
                    res = requests.post("http://127.0.0.1:8000/upload", files=files)
                    if res.status_code == 200:
                        file_id = res.json()["file_id"]
                        st.session_state.file_id = file_id
                        st.session_state.file_name = uploaded_file.name
                        st.success(f"فایل {uploaded_file.name} با موفقیت پردازش شد!")
                    else:
                        st.error(f"خطا در آپلود: {res.text}")
                except Exception as e:
                    st.error(f"خطا در ارتباط با سرور: {e}")

    if st.session_state.file_name:
        st.info(f"📎 فایل فعال: {st.session_state.file_name}")
        if st.button("حذف فایل از حافظه", use_container_width=True):
            st.session_state.file_id = None
            st.session_state.file_name = None
            st.rerun()

    st.divider()

    if st.button("🔄 شروع چت جدید", use_container_width=True):
        st.session_state.messages = []
        st.session_state.chat_id = str(uuid.uuid4())
        st.session_state.file_id = None
        st.session_state.file_name = None
        st.rerun()

# --- نمایش تاریخچه چت ---
for message in st.session_state.messages:
    with st.chat_message(
        message["role"], avatar="👤" if message["role"] == "user" else "🤖"
    ):
        st.markdown(message["content"])

# --- دریافت پیام جدید از کاربر ---
if prompt := st.chat_input("پیام خود را اینجا بنویسید..."):
    # نمایش پیام کاربر در صفحه
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)

    # ذخیره پیام کاربر در حافظه ظاهری
    st.session_state.messages.append({"role": "user", "content": prompt})

    # ارسال به بک‌اند
    payload = {
        "chat_id": st.session_state.chat_id,
        "message": prompt,
        "file_id": st.session_state.file_id,
    }

    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("در حال فکر کردن..."):
            try:
                res = requests.post(
                    "http://127.0.0.1:8000/chat", json=payload, timeout=90
                )

                if res.status_code == 200:
                    data = res.json()
                    if "reply" in data:
                        ai_reply = data["reply"]
                        st.markdown(ai_reply)
                        st.session_state.messages.append(
                            {"role": "assistant", "content": ai_reply}
                        )
                    else:
                        st.error(f"خطای بک‌اند: {data.get('error')}")
                else:
                    st.error(f"خطای ارتباط با سرور (کد {res.status_code})")
            except requests.exceptions.Timeout:
                st.error("زمان پاسخگویی سرور به پایان رسید.")
            except Exception as e:
                st.error(f"خطای غیرمنتظره: {e}")
