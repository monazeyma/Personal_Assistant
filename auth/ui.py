import streamlit as st

from auth import service
from ui.theme import brand


def require_login() -> dict:
    """تا کاربر وارد نشده، فقط صفحه‌ی ورود دیده می‌شود."""
    if "user" not in st.session_state:
        _auth_screen()
        st.stop()
    return st.session_state["user"]


def account_menu(user: dict) -> None:
    """کادر حساب که بسته است و با کلیک باز می‌شود."""
    with st.sidebar.expander(f"👤 {user['username']}", expanded=False):
        if not user["is_admin"]:
            with st.form("change_password", clear_on_submit=True):
                old = st.text_input("رمز فعلی", type="password")
                new = st.text_input("رمز جدید", type="password")
                if st.form_submit_button("تغییر رمز"):
                    try:
                        service.change_password(user["id"], old, new)
                        st.success("رمز تغییر کرد.")
                    except service.AuthError as error:
                        st.error(str(error))
        if st.button("خروج", use_container_width=True):
            st.session_state.clear()
            st.rerun()


def _enter(action, *values):
    try:
        user = action(*values)
    except service.AuthError as error:
        st.error(str(error))
        return
    st.session_state.clear()
    st.session_state["user"] = user
    st.rerun()


def _go(view: str):
    st.session_state["auth_view"] = view


def _auth_screen():
    view = st.session_state.get("auth_view", "landing")
    _, middle, _ = st.columns([1, 1.3, 1])
    with middle.container(border=True, key="auth_card"):
        if view == "login":
            _login_form()
        elif view == "register":
            _register_form()
        else:
            brand("دستیار هوشمند شخصی شما")
            st.button("ورود", type="primary", use_container_width=True,
                      on_click=_go, args=("login",))
            st.button("ثبت‌نام", use_container_width=True, on_click=_go, args=("register",))


def _login_form():
    brand("خوش آمدید! برای ادامه وارد حساب خود شوید")
    with st.form("login"):
        email = st.text_input("ایمیل", placeholder="you@example.com")
        password = st.text_input("رمز عبور", type="password")
        if st.form_submit_button("ورود", type="primary", use_container_width=True):
            _enter(service.login, email, password)
    st.button("حساب ندارید؟ ثبت‌نام کنید", use_container_width=True,
              on_click=_go, args=("register",))


def _register_form():
    brand("برای استفاده از دستیار هوشمند ثبت‌نام کنید")
    with st.form("signup"):
        username = st.text_input("نام کاربری")
        email = st.text_input("ایمیل", placeholder="you@example.com")
        password = st.text_input("رمز عبور", type="password", placeholder="حداقل ۴ کاراکتر")
        confirm = st.text_input("تکرار رمز عبور", type="password")
        if st.form_submit_button("ثبت‌نام", type="primary", use_container_width=True):
            if password != confirm:
                st.error("تکرار رمز یکسان نیست.")
            else:
                _enter(service.signup, username, email, password)
    st.button("قبلاً ثبت‌نام کرده‌اید؟ ورود", use_container_width=True,
              on_click=_go, args=("login",))
