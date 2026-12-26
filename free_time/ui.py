from datetime import time

import streamlit as st

from free_time.graph import build_free_time_graph
from free_time.logic import clock


def show_free_time(user: dict):
    st.header("⏰ ساعت‌های آزاد")

    count = st.slider("چند روز آینده؟", 1, 30, 7)
    first, second = st.columns(2)
    start = first.time_input("شروع روز", time(8, 0))
    end = second.time_input("پایان روز", time(23, 0))
    if start >= end:
        st.warning("پایان روز باید بعد از شروع آن باشد.")
        return

    result = build_free_time_graph().invoke({
        "user_id": user["id"],
        "days_count": count,
        "day_start": start.hour * 60 + start.minute,
        "day_end": end.hour * 60 + end.minute,
    })["result"]

    for day in result:
        with st.container(border=True):
            total = sum(b - a for a, b in day["free"])
            st.markdown(f"**{day['label']}**")
            if day["free"]:
                st.write(f"جمع وقت آزاد: {total // 60} ساعت و {total % 60} دقیقه")
                for a, b in day["free"]:
                    st.success(f"از {clock(a)} تا {clock(b)}")
            else:
                st.error("وقت آزادی نداری.")
            if day["unknown"]:
                st.caption("ساعت این کارها مشخص نبود: " + "، ".join(day["unknown"]))
