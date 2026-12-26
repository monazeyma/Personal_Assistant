import streamlit as st

from app.dates import next_days
from daily_planning.graph import build_planner_graph
from my_plan.store import get_tasks, save_plan


def show_daily_planning(user: dict):
    st.header("🗓️ برنامه‌ریزی")

    mode = st.radio("نوع برنامه", [ "هفتگی", "دلخواه"], horizontal=True)
    if mode == "هفتگی":
        count = 7
    else:
        count = st.number_input("چند روز؟", min_value=1, max_value=30, value=3)

    with st.form("plan_form"):
        general = st.text_area("کارهای کلی (خودم بین روزها پخش می‌کنم)")
        day_tasks = [st.text_area(label, key=f"day_{i}")
                     for i, label in enumerate(next_days(count))]
        submitted = st.form_submit_button("برنامه‌ریزی کن ✨")

    if not submitted:
        return
    if not (general or any(day_tasks)):
        st.warning("حداقل یک کار بنویس.")
        return

    try:
          with st.spinner("در حال برنامه‌ریزی..."):
            saved = get_tasks(user["id"])
            existing = [
                "، ".join(f"{t['time']} {t['task']}" for t in saved if t["day"] == label[-11:-1])
                for label in next_days(count)
            ]
            result = build_planner_graph().invoke(
                {"name": user["username"], "day_tasks": day_tasks,
                 "general_tasks": general, "existing": existing})
          save_plan(user["id"], result["days"])
    except Exception as error:
        st.error(f"خطا: {error}")
        return
    st.success("برنامه ساخته و در «برنامه من» ذخیره شد ✅")