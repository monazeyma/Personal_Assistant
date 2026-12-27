import html

import streamlit as st

from app.dates import next_day_infos, today_date
from daily_planning.graph import build_planner_graph
from free_time.logic import parse_range
from my_plan.store import get_tasks, save_plan
from ui.theme import fa_digits, ltr_badge, page_header, section_heading


def show_daily_planning(user: dict, plan_page=None):
    tz_name = st.session_state.get("timezone")
    today_iso = today_date(tz_name).isoformat()

    page_header(
        "🗓️ برنامه‌ریزی هوشمند",
        "کارهای کلی و اختصاصی هر روز را بنویس تا زمان‌بندی منظم، واقع‌بینانه و بدون تداخل بسازم.",
    )

    with st.container(border=True, key="plan_mode"):
        c_mode, c_num = st.columns([2.2, 1])
        mode = c_mode.radio(
            "بازه برنامه‌ریزی",
            ["۳ روز آینده", "هفتگی (۷ روز)", "دلخواه"],
            horizontal=True,
        )
        if mode == "۳ روز آینده":
            count = 3
        elif mode == "هفتگی (۷ روز)":
            count = 7
        else:
            count = int(c_num.number_input("تعداد روزها", min_value=1, max_value=30, value=5))

    day_infos = next_day_infos(count, tz_name)
    saved = get_tasks(user["id"])

    existing_by_day: list[list] = []
    for info in day_infos:
        existing_by_day.append([t for t in saved if t["day"] == info["iso"]])

    with st.form("plan_form"):
        with st.container(border=True, key="plan_general"):
            general = st.text_area(
                "✨ کارهای کلی (به‌صورت متعادل بین روزها پخش می‌شوند)",
                placeholder="مثلاً: ۳ ساعت مطالعه پایتون، ۱ ساعت ورزش، خرید خانه، مرتب کردن ایمیل‌ها...",
                height=105,
            )
            st.caption("هر کار یا مدت‌زمان مدنظرت را ساده و طبیعی بنویس؛ جلسات مطالعه به‌شکل ۹۰ دقیقه‌ای + استراحت تنظیم می‌شوند.")

        section_heading("کارهای اختصاصی هر روز", "اگر کاری فقط مربوط به یک روز خاص است، در همان کادر وارد کن")

        day_tasks: list[str] = [""] * len(day_infos)
        for row_start in range(0, len(day_infos), 2):
            cols = st.columns(2)
            for offset, col in enumerate(cols):
                idx = row_start + offset
                if idx >= len(day_infos):
                    break
                info = day_infos[idx]
                day_saved = existing_by_day[idx]
                today_tag = "<span class='pill pill-accent'>امروز</span>" if info["iso"] == today_iso else ""
                with col.container(border=True, key=f"plan_day_{idx}"):
                    st.markdown(
                        f"<div class='day-input-head'>"
                        f"<span class='day-input-title'>{html.escape(info['label'])}</span>"
                        f"{today_tag}"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                    if day_saved:
                        preview_txt = "، ".join(
                            f"{t['time']} {t['task']}" for t in day_saved[:2]
                        )
                        extra = f" و {fa_digits(len(day_saved) - 2)} مورد دیگر" if len(day_saved) > 2 else ""
                        st.markdown(
                            f"<div class='day-existing-hint'>📌 {fa_digits(len(day_saved))} کار ثبت‌شده: "
                            f"{html.escape(preview_txt)}{extra}</div>",
                            unsafe_allow_html=True,
                        )
                    day_tasks[idx] = st.text_area(
                        info["label"],
                        key=f"day_{idx}",
                        label_visibility="collapsed",
                        placeholder="مثلاً: جلسه تیمی ساعت 10:00 تا 11:00...",
                        height=95,
                    )

        submitted = st.form_submit_button("✨ ساخت برنامه هوشمند", type="primary", use_container_width=True)

    if submitted:
        if not (general.strip() or any(t.strip() for t in day_tasks)):
            st.warning("حداقل یک کار کلی یا روزانه وارد کن.")
        else:
            try:
                with st.spinner("در حال طراحی و بررسی تداخل‌های برنامه..."):
                    existing = []
                    existing_ranges = []
                    for day_saved in existing_by_day:
                        existing.append("، ".join(f"{t['time']} {t['task']}" for t in day_saved))
                        ranges = []
                        for t in day_saved:
                            parsed = parse_range(t["time"])
                            if parsed:
                                ranges.append(parsed)
                        existing_ranges.append(ranges)

                    result = build_planner_graph().invoke({
                        "name": user["username"],
                        "day_infos": day_infos,
                        "day_tasks": day_tasks,
                        "general_tasks": general,
                        "existing": existing,
                        "existing_ranges": existing_ranges,
                        "retry_count": 0,
                        "validation_errors": [],
                    })

                if len(result.get("days", [])) != len(day_infos):
                    st.error("ساخت برنامه با تعداد روز درست ناموفق بود. لطفاً دوباره امتحان کن.")
                    return

                save_plan(user["id"], result["days"])
                st.session_state["last_generated_plan"] = {
                    "days": result["days"],
                    "is_valid": result.get("is_valid", True),
                    "errors": result.get("validation_errors", []),
                }
            except Exception as error:
                st.error(f"خطا: {error}")
                return

    last_plan = st.session_state.get("last_generated_plan")
    if last_plan:
        st.success("برنامه ساخته و در «برنامه من» ذخیره شد ✅")
        if not last_plan["is_valid"] and last_plan["errors"]:
            notes = "\n".join(f"- {err}" for err in last_plan["errors"])
            st.warning(f"برنامه ذخیره شد، اما چند نکته برای بررسی باقی ماند:\n{notes}")

        act1, act2, _ = st.columns([1.2, 1, 2])
        if plan_page is not None:
            if act1.button("📋 مشاهده در «برنامه من»", type="primary", use_container_width=True):
                st.switch_page(plan_page)
        if act2.button("✕ بستن پیش‌نمایش", use_container_width=True):
            st.session_state.pop("last_generated_plan", None)
            st.rerun()

        section_heading("پیش‌نمایش برنامه ساخته‌شده")
        days = last_plan["days"]
        for row_start in range(0, len(days), 2):
            cols = st.columns(2)
            for offset, col in enumerate(cols):
                idx = row_start + offset
                if idx >= len(days):
                    break
                day = days[idx]
                with col.container(border=True, key=f"plan_preview_day_{idx}"):
                    st.markdown(
                        f"<div class='ft-head'>"
                        f"<span class='ft-title'>{html.escape(day['date'])}</span>"
                        f"<span class='pill pill-accent'>{fa_digits(len(day['items']))} فعالیت</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                    if not day["items"]:
                        st.caption("بدون فعالیت جدید برای این روز")
                    else:
                        rows_html = "".join(
                            f"<div class='preview-item'>"
                            f"<span class='preview-task'>{html.escape(item['task'])}</span>"
                            f"{ltr_badge(item['time'], 'accent')}"
                            f"</div>"
                            for item in day["items"]
                        )
                        st.markdown(rows_html, unsafe_allow_html=True)
