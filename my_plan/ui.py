from datetime import date, time, timedelta
import html
from itertools import groupby

import streamlit as st

from app.dates import date_label, today_date
from my_plan import store
from ui.theme import empty_state, fa_digits, kpi_card, page_header

COLORS = ["#7C6AEF", "#0F9D7A", "#3B82F6", "#D98A1A", "#9333EA", "#0891B2"]


def _toggle(user_id, task_id):
    store.set_done(user_id, task_id, st.session_state[f"done_{task_id}"])


def _quick_add_panel(user: dict, today) -> None:
    with st.expander("➕ افزودن کار دستی", expanded=False):
        with st.form("quick_add_task", clear_on_submit=True):
            c_day, c_start, c_end = st.columns([1.3, 1, 1])
            chosen_day = c_day.date_input("تاریخ", value=today)
            start_t = c_start.time_input("شروع", value=time(9, 0))
            end_t = c_end.time_input("پایان", value=time(10, 0))
            title = st.text_input("عنوان کار", placeholder="مثلاً: تمرین زبان یا جلسه پروژه")
            submitted = st.form_submit_button("ثبت در برنامه", type="primary", use_container_width=True)

        if submitted:
            cleaned = title.strip()
            if not cleaned:
                st.warning("عنوان کار نمی‌تواند خالی باشد.")
            elif end_t <= start_t:
                st.warning("ساعت پایان باید بعد از ساعت شروع باشد.")
            else:
                time_range = f"{start_t.strftime('%H:%M')} - {end_t.strftime('%H:%M')}"
                store.save_plan(
                    user["id"],
                    [
                        {
                            "iso": chosen_day.isoformat(),
                            "date": date_label(chosen_day),
                            "items": [{"time": time_range, "task": cleaned}],
                        }
                    ],
                )
                st.success("کار جدید به برنامه اضافه شد ✅")
                st.rerun()


def show_my_plan(user: dict, planning_page=None):
    tz_name = st.session_state.get("timezone")
    today = today_date(tz_name)
    today_iso = today.isoformat()

    page_header(
        "📋 برنامه من",
        "کارهای روزانه‌ات را پیگیری کن، تیک انجام بزن یا سریع کار جدید اضافه کن.",
    )

    _quick_add_panel(user, today)

    f_col, btn_col = st.columns([2.1, 1.35])
    period = f_col.radio(
        "نمایش روزها",
        ["امروز و آینده", "همه روزها", "روزهای گذشته"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if period == "امروز و آینده":
        tasks = store.get_tasks(user["id"], start_day=today_iso)
    elif period == "روزهای گذشته":
        yesterday = (today - timedelta(days=1)).isoformat()
        tasks = store.get_tasks(user["id"], end_day=yesterday)
    else:
        tasks = store.get_tasks(user["id"])

    done = sum(t["done"] for t in tasks)
    btn_col.button(
        "🧹 حذف انجام‌شده‌ها",
        disabled=not done,
        use_container_width=True,
        on_click=store.delete_done,
        args=(user["id"],),
    )

    if not tasks:
        if period != "همه روزها" and store.get_tasks(user["id"]):
            empty_state(
                "🗂️",
                f"در «{period}» کاری ثبت نشده",
                "برای دیدن بقیه کارها فیلتر را روی «همه روزها» بگذار یا از بالا یک کار جدید اضافه کن.",
            )
        else:
            empty_state(
                "📋",
                "هنوز برنامه‌ای نداری",
                "می‌توانی با هوش مصنوعی یک برنامه کامل بسازی یا از بخش «افزودن کار دستی» در بالا شروع کنی.",
            )
            if planning_page is not None:
                _, mid, _ = st.columns([1.2, 1.1, 1.2])
                if mid.button("🗓️ ساخت برنامه هوشمند", type="primary", use_container_width=True):
                    st.switch_page(planning_page)
        return

    remaining = len(tasks) - done
    pct = round(done * 100 / len(tasks))
    k1, k2, k3 = st.columns(3)
    k1.markdown(kpi_card("کل کارها", fa_digits(len(tasks)), f"در فیلتر «{period}»", "accent"), unsafe_allow_html=True)
    k2.markdown(kpi_card("انجام‌شده", fa_digits(done), f"{fa_digits(pct)}٪ پیشرفت", "success"), unsafe_allow_html=True)
    k3.markdown(kpi_card("باقی‌مانده", fa_digits(remaining), "آماده انجام", "warning" if remaining else "success"), unsafe_allow_html=True)

    st.progress(done / len(tasks), text=f"پیشرفت کلی: {fa_digits(done)} از {fa_digits(len(tasks))} کار ({fa_digits(pct)}٪)")

    days = [list(group) for _, group in groupby(tasks, key=lambda t: t["day"])]
    for index, day_tasks in enumerate(days):
        if index % 2 == 0:
            columns = st.columns(2)
        with columns[index % 2].container(border=True, key=f"myplan_day_{index}"):
            color = COLORS[index % len(COLORS)]
            try:
                display_label = date_label(date.fromisoformat(day_tasks[0]["day"]))
            except ValueError:
                display_label = day_tasks[0]["label"]
            safe_label = html.escape(display_label)
            day_done = sum(t["done"] for t in day_tasks)
            today_pill = "<span class='pill pill-light'>امروز</span>" if day_tasks[0]["day"] == today_iso else ""
            st.html(
                f"<div dir='rtl' class='plan-day-header' style='background:{color};'>"
                f"<span class='plan-day-title'>{safe_label}</span>"
                f"<span class='plan-day-badges'>{today_pill}"
                f"<span class='pill pill-light'>{fa_digits(day_done)}/{fa_digits(len(day_tasks))}</span>"
                f"</span></div>"
            )
            for t in day_tasks:
                check, remove = st.columns([4.4, 1.1], vertical_alignment="center")
                task_label = f"~~{t['task']}~~" if t["done"] else t["task"]
                text = f"{task_label}  \n:gray[\u2066{t['time']}\u2069]"
                check.checkbox(
                    text,
                    value=bool(t["done"]),
                    key=f"done_{t['id']}",
                    on_change=_toggle,
                    args=(user["id"], t["id"]),
                )
                remove.button(
                    "🗑️",
                    key=f"delete_{t['id']}",
                    help="حذف این کار",
                    on_click=store.delete_task,
                    args=(user["id"], t["id"]),
                )
