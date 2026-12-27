import streamlit as st

from auth import service
from ui.theme import brand, render_dark_toggle

_PREF_KEYS = ("dark_mode_pref", "timezone_pref")


def _reset_session(user: dict | None = None) -> None:
    preserved = {key: st.session_state[key] for key in _PREF_KEYS if key in st.session_state}
    st.session_state.clear()
    st.session_state.update(preserved)
    if user is not None:
        st.session_state["user"] = user


def require_login() -> dict:
    """تا کاربر وارد نشده، فقط صفحه‌ی ورود دیده می‌شود."""
    if "user" not in st.session_state:
        _auth_screen()
        st.stop()
    return st.session_state["user"]


def account_menu(user: dict) -> None:
    """کادر حساب کاربری در سایدبار."""
    with st.sidebar.expander(f"👤 {user['username']}", expanded=False):
        if not user["is_admin"]:
            with st.form("change_password", clear_on_submit=True):
                old = st.text_input("رمز فعلی", type="password")
                new = st.text_input("رمز جدید", type="password")
                if st.form_submit_button("تغییر رمز", use_container_width=True):
                    try:
                        service.change_password(user["id"], old, new)
                        st.success("رمز عبور با موفقیت تغییر کرد.")
                    except service.AuthError as error:
                        st.error(str(error))
        if st.button("خروج از حساب", use_container_width=True):
            _reset_session()
            st.rerun()


def _enter(action, *values):
    try:
        user = action(*values)
    except service.AuthError as error:
        st.error(str(error))
        return
    _reset_session(user)
    st.rerun()


def _auth_screen():
    st.markdown(
        "<style>"
        "[data-testid='stSidebar'], [data-testid='collapsedControl'], "
        "[data-testid='stSidebarCollapsedControl'] { display: none !important; }"
        "</style>",
        unsafe_allow_html=True,
    )

    _, middle, _ = st.columns([1, 1.55, 1])
    with middle.container(border=True, key="auth_card"):
        _, toggle_col = st.columns([1.2, 1.35])
        with toggle_col:
            render_dark_toggle(key="auth_dark_toggle")
        brand("برنامه‌ریزی هوشمند، مدیریت کارها و زمان آزاد شما")
        login_tab, register_tab = st.tabs(["ورود به حساب", "ساخت حساب جدید"])
        with login_tab:
            _login_form()
        with register_tab:
            _register_form()


def _login_form():
    with st.form("login"):
        email = st.text_input("ایمیل", placeholder="you@example.com")
        password = st.text_input("رمز عبور", type="password", placeholder="رمز عبور خود را وارد کنید")
        if st.form_submit_button("ورود به حساب", type="primary", use_container_width=True):
            _enter(service.login, email, password)


def _register_form():
    with st.form("signup"):
        username = st.text_input("نام کاربری", placeholder="مثلاً: علی رضایی")
        email = st.text_input("ایمیل", placeholder="you@example.com")
        password = st.text_input("رمز عبور", type="password", placeholder="یک رمز قوی انتخاب کنید")
        confirm = st.text_input("تکرار رمز عبور", type="password", placeholder="رمز را دوباره وارد کنید")
        st.markdown(
            "<div class='auth-hint'>رمز عبور باید حداقل <b>۸ کاراکتر</b> و شامل "
            "<b>حرف بزرگ</b>، <b>حرف کوچک</b> و یک <b>نماد</b> (مثل <code>@</code> یا <code>_</code>) باشد.</div>",
            unsafe_allow_html=True,
        )
        if st.form_submit_button("ساخت حساب جدید", type="primary", use_container_width=True):
            if password != confirm:
                st.error("تکرار رمز یکسان نیست.")
            else:
                _enter(service.signup, username, email, password)
