import html
import os

import streamlit as st

from app.dates import COMMON_TIMEZONES, DEFAULT_TIMEZONE, date_label, today_date
from auth.ui import account_menu, require_login
from daily_planning.ui import show_daily_planning
from exam_generation.ui import show_exam_generation, show_selected
from free_time.logic import free_slots, parse_range
from free_time.ui import show_free_time
from my_plan import store
from my_plan.ui import show_my_plan
from ui.theme import (
    apply_theme,
    data_uri,
    empty_state,
    fa_digits,
    format_duration,
    kpi_card,
    render_dark_toggle,
    section_heading,
)


st.set_page_config(
    page_title="دستیار هوشمند شخصی",
    page_icon="ui/assets/logo.svg",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Keep non-widget preference keys in sync before apply_theme() runs
if "dark_mode_pref" not in st.session_state:
    st.session_state["dark_mode_pref"] = bool(st.session_state.get("dark_mode", False))

apply_theme()

user = require_login()


def _timezone_options() -> list[str]:
    env_tz = (os.getenv("TIMEZONE") or DEFAULT_TIMEZONE).strip() or DEFAULT_TIMEZONE
    options = list(COMMON_TIMEZONES)
    if env_tz not in options:
        options.insert(0, env_tz)
    return options


def _get_timezone() -> str:
    options = _timezone_options()
    default_tz = (os.getenv("TIMEZONE") or DEFAULT_TIMEZONE).strip() or DEFAULT_TIMEZONE
    tz = st.session_state.get("timezone_pref") or st.session_state.get("timezone") or default_tz
    if tz not in options:
        tz = default_tz if default_tz in options else options[0]
    st.session_state["timezone_pref"] = tz
    st.session_state["timezone"] = tz
    return tz


def _render_feature_card(column, page, description: str, image: str, ready: bool) -> None:
    with column.container(border=True, key=f"card_{page.url_path}"):
        if ready:
            badge_html = "<span class='badge badge-ready'>فعال</span>"
            inner = (
                f"<div class='card-active-box' dir='rtl'>"
                f"<div class='visual-stage'><img src='{data_uri(image)}' alt='{html.escape(page.title)}'></div>"
                f"<div class='card-meta'>"
                f"<div class='card-title'>{html.escape(page.title)}</div>"
                f"{badge_html}"
                f"</div>"
                f"<p class='card-desc'>{html.escape(description)}</p>"
                f"</div>"
            )
        else:
            badge_html = "<span class='badge badge-soon'>به‌زودی</span>"
            inner = (
                f"<div class='soon-layout' dir='rtl'>"
                f"<div class='visual-stage soon'><img src='{data_uri(image)}' alt='{html.escape(page.title)}'></div>"
                f"<div class='soon-copy'>"
                f"<div class='card-meta'>"
                f"<div class='card-title'>{html.escape(page.title)}</div>"
                f"{badge_html}"
                f"</div>"
                f"<p class='card-desc'>{html.escape(description)}</p>"
                f"</div>"
                f"</div>"
            )
        st.markdown(inner, unsafe_allow_html=True)
        if st.button(page.title, key=f"open_{page.url_path}"):
            st.switch_page(page)


def home():
    tz_name = _get_timezone()
    today = today_date(tz_name)
    today_iso = today.isoformat()
    safe_username = html.escape(user["username"])

    st.markdown(
        f"<div class='hero-banner' dir='rtl'>"
        f"<div class='hero-badge'>📅 {html.escape(date_label(today))}</div>"
        f"<h1 class='hero-title'>سلام {safe_username} 👋</h1>"
        f"<p class='hero-sub'>امروز چه کاری می‌تونم برات انجام بدم؟ از ابزارهای فعال پایین شروع کن.</p>"
        f"</div>",
        unsafe_allow_html=True,
    )

    all_tasks = store.get_tasks(user["id"])
    today_tasks = [t for t in all_tasks if t["day"] == today_iso]
    upcoming_tasks = [t for t in all_tasks if t["day"] >= today_iso]

    today_done = sum(t["done"] for t in today_tasks)
    today_left = len(today_tasks) - today_done
    if today_tasks:
        today_value = f"{fa_digits(today_left)} باقی‌مانده"
        today_hint = f"{fa_digits(today_done)} از {fa_digits(len(today_tasks))} کار انجام شده"
        today_tone = "success" if today_left == 0 else "accent"
    else:
        today_value = "آزاد"
        today_hint = "برای امروز کاری ثبت نشده"
        today_tone = "success"

    if upcoming_tasks:
        up_done = sum(t["done"] for t in upcoming_tasks)
        pct = round(up_done * 100 / len(upcoming_tasks))
        progress_value = f"{fa_digits(pct)}٪"
        progress_hint = f"{fa_digits(up_done)} از {fa_digits(len(upcoming_tasks))} کار امروز و آینده"
        progress_tone = "success" if pct == 100 else "accent"
    else:
        progress_value = "۰٪"
        progress_hint = "هنوز برنامه‌ای نساخته‌ای"
        progress_tone = "warning"

    today_ranges = [r for t in today_tasks if (r := parse_range(t["time"]))]
    free_today = sum(b - a for a, b in free_slots(today_ranges, 8 * 60, 23 * 60))
    free_value = format_duration(free_today)
    free_tone = "success" if free_today >= 120 else ("warning" if free_today > 0 else "danger")

    k1, k2, k3 = st.columns(3)
    k1.markdown(kpi_card("کارهای امروز", today_value, today_hint, today_tone), unsafe_allow_html=True)
    k2.markdown(kpi_card("پیشرفت برنامه آینده", progress_value, progress_hint, progress_tone), unsafe_allow_html=True)
    k3.markdown(kpi_card("وقت آزاد امروز (۰۸ تا ۲۳)", free_value, "بر اساس کارهای ثبت‌شده‌ی امروز", free_tone), unsafe_allow_html=True)

    section_heading("ابزارهای فعال", "ابزارهای آماده برای برنامه‌ریزی، مدیریت زمان و مطالعه", f"{fa_digits(len(ACTIVE_CARDS))} ابزار")
    for start in range(0, len(ACTIVE_CARDS), 2):
        row = ACTIVE_CARDS[start:start + 2]
        for col, (page, text, image) in zip(st.columns(2), row):
            _render_feature_card(col, page, text, image, ready=True)

    section_heading("به‌زودی", "قابلیت‌های جدید در دست طراحی و پیاده‌سازی هستند", f"{fa_digits(len(SOON_CARDS))} بخش")
    for col, (page, text, image) in zip(st.columns(len(SOON_CARDS)), SOON_CARDS):
        _render_feature_card(col, page, text, image, ready=False)


def planning():
    show_daily_planning(user, plan_page)


def my_plan():
    show_my_plan(user, planning_page)


def free_time():
    show_free_time(user, planning_page)


def exam():
    show_exam_generation(user)


def selected():
    show_selected(user)


def coming_soon(title: str, description: str, image: str):
    def page():
        empty_state(
            "🚧",
            f"{title} — به‌زودی",
            f"{description} این بخش در حال توسعه است و به‌زودی فعال می‌شود.",
            image=image,
        )
        _, mid, _ = st.columns([1.2, 1, 1.2])
        if mid.button("🏠 بازگشت به خانه", type="primary", use_container_width=True):
            st.switch_page(home_page)
    return page


st.logo("ui/assets/logo.svg", icon_image="ui/assets/logo.svg")
home_page = st.Page(home, title="خانه", icon="🏠", default=True)
planning_page = st.Page(planning, title="برنامه‌ریزی روزانه", icon="🗓️", url_path="planning")
plan_page = st.Page(my_plan, title="برنامه من", icon="📋", url_path="my-plan")
free_page = st.Page(free_time, title="ساعت‌های آزاد", icon="⏰", url_path="free-time")
exam_page = st.Page(exam, title="تولید سؤال امتحان", icon="📝", url_path="exam")
selected_page = st.Page(selected, title="سؤال‌های انتخابی", icon="⭐", url_path="selected-questions")

ACTIVE_CARDS = [
    (planning_page, "ساخت زمان‌بندی هوشمند، متعادل و بدون تداخل با هوش مصنوعی.", "daily_planing.png"),
    (plan_page, "مدیریت کارها، افزودن کار دستی و پیگیری پیشرفت هر روز.", "my_plan.svg"),
    (free_page, "نمایش تایم‌های خالی هر روز روی خط زمانی خوانا.", "free_time.svg"),
    (exam_page, "طراحی سؤال تمرینی هدفمند از روی جزوه، فایل یا منابع علمی.", "question.png"),
]


def _soon(title: str, icon: str, path: str, description: str, image: str):
    return (st.Page(coming_soon(title, description, image), title=title, icon=icon, url_path=path), description, image)


SOON_CARDS = [
    _soon("جست‌وجوی محصول", "🛍️", "products", "پیدا کردن و مقایسه‌ی محصول مناسب بر اساس نیاز و بودجه.", "shoping.png"),
    _soon("جست‌وجوی رستوران", "🍽️", "restaurants", "پیشنهاد رستوران بر اساس مکان، بودجه و نوع غذا.", "resturant.png"),
    _soon("تصحیح پاسخ امتحان", "✅", "grading", "بررسی اشتباهات و نمره‌دهی دقیق بر اساس بارم.", "answer.png"),
]

navigation = st.navigation({
    "اصلی": [home_page, planning_page, plan_page, free_page],
    "تحصیلی": [exam_page, selected_page],
    "به‌زودی": [card[0] for card in SOON_CARDS],
})

tz_options = _timezone_options()
current_tz = _get_timezone()
st.session_state["tz_widget"] = current_tz

st.sidebar.markdown("<div class='sidebar-divider'></div><div class='sidebar-section-label'>تنظیمات</div>", unsafe_allow_html=True)
render_dark_toggle(container=st.sidebar, key="sidebar_dark_toggle")
st.sidebar.selectbox(
    "🌍 منطقه زمانی",
    options=tz_options,
    key="tz_widget",
    on_change=lambda: st.session_state.update({
        "timezone_pref": st.session_state["tz_widget"],
        "timezone": st.session_state["tz_widget"],
    }),
)
account_menu(user)
navigation.run()
