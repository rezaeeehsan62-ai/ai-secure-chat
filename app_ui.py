import uuid

import requests
import streamlit as st

st.set_page_config(page_title="چت‌بات امن", page_icon="🛡️", layout="wide")

# --- تنظیمات اولیه در حافظه Streamlit ---
if "token" not in st.session_state:
    st.session_state.token = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "chat_id" not in st.session_state:
    st.session_state.chat_id = str(uuid.uuid4())
if "file_id" not in st.session_state:
    st.session_state.file_id = None
if "file_name" not in st.session_state:
    st.session_state.file_name = None

# --- صفحه لاگین و ثبت‌نام ---
if st.session_state.token is None:
    st.title("🔐 ورود / ثبت‌نام در سیستم")
    tab1, tab2 = st.tabs(["ورود", "ثبت‌نام"])

    with tab1:
        st.subheader("ورود به حساب")
        login_user = st.text_input("نام کاربری", key="login_user")
        login_pass = st.text_input("رمز عبور", type="password", key="login_pass")
        if st.button("ورود"):
            res = requests.post(
                "http://127.0.0.1:8000/login",
                json={"username": login_user, "password": login_pass},
            )
            if res.status_code == 200:
                st.session_state.token = res.json()["access_token"]
                st.success("ورود موفقیت‌آمیز بود!")
                st.rerun()
            else:
                st.error("نام کاربری یا رمز عبور اشتباه است")

    with tab2:
        st.subheader("ساخت حساب جدید")
        reg_user = st.text_input("نام کاربری جدید", key="reg_user")
        reg_pass = st.text_input("رمز عبور جدید", type="password", key="reg_pass")
        if st.button("ثبت‌نام"):
            res = requests.post(
                "http://127.0.0.1:8000/register",
                json={"username": reg_user, "password": reg_pass},
            )
            if res.status_code == 200:
                st.success("ثبت‌نام موفق! حالا می‌توانید وارد شوید.")
            else:
                st.error(res.json().get("detail", "خطا در ثبت‌نام"))

# --- صفحه چت (فقط اگر لاگین کرده باشد) ---
else:
    headers = {"Authorization": f"Bearer {st.session_state.token}"}

    with st.sidebar:
        st.header("👤 حساب کاربری")
        if st.button("🚪 خروج از حساب", use_container_width=True):
            st.session_state.token = None
            st.session_state.messages = []
            st.rerun()

        st.divider()
        st.header("📂 مدیریت فایل‌ها")
        uploaded_file = st.file_uploader(
            "فایل (TXT, PDF, Excel, CSV)", type=["txt", "pdf", "xlsx", "xls", "csv"]
        )

        if uploaded_file is not None:
            if st.button("آپلود به سرور", use_container_width=True):
                with st.spinner("در حال پردازش..."):
                    files = {
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type,
                        )
                    }
                    # ارسال توکن برای احراز هویت
                    res = requests.post(
                        "http://127.0.0.1:8000/upload", files=files, headers=headers
                    )
                    if res.status_code == 200:
                        st.session_state.file_id = res.json()["file_id"]
                        st.session_state.file_name = uploaded_file.name
                        st.success("فایل پردازش شد!")
                    else:
                        st.error(f"خطا: {res.text}")

        if st.session_state.file_name:
            st.info(f"📎 فایل فعال: {st.session_state.file_name}")

        st.divider()
        if st.button("🔄 چت جدید", use_container_width=True):
            st.session_state.messages = []
            st.session_state.chat_id = str(uuid.uuid4())
            st.session_state.file_id = None
            st.session_state.file_name = None
            st.rerun()

    st.title("🛡️ چت‌بات امن و هوشمند")

    for message in st.session_state.messages:
        with st.chat_message(
            message["role"], avatar="👤" if message["role"] == "user" else "🤖"
        ):
            st.markdown(message["content"])

    if prompt := st.chat_input("پیام خود را بنویسید..."):
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        payload = {
            "chat_id": st.session_state.chat_id,
            "message": prompt,
            "file_id": st.session_state.file_id,
        }

        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("در حال فکر کردن..."):
                res = requests.post(
                    "http://127.0.0.1:8000/chat", json=payload, headers=headers
                )
                if res.status_code == 200:
                    data = res.json()
                    if "reply" in data:
                        st.markdown(data["reply"])
                        st.session_state.messages.append(
                            {"role": "assistant", "content": data["reply"]}
                        )
                    else:
                        st.error(data.get("error"))
                elif res.status_code == 401:
                    st.error("نشست شما منقضی شده است. لطفا دوباره وارد شوید.")
                else:
                    st.error("خطا در ارتباط با سرور")
