from datetime import time
import html

import streamlit as st

from app.dates import next_day_infos
from free_time.graph import build_free_time_graph
from free_time.logic import clock
from ui.theme import fa_digits, format_duration, kpi_card, page_header


def _build_timeline_html(free_ranges: list[tuple[int, int]], day_start: int, day_end: int) -> str:
    span = max(1, day_end - day_start)
    segments = []
    cursor = day_start
    for a, b in sorted(free_ranges):
        a_clamped = max(day_start, min(day_end, a))
        b_clamped = max(day_start, min(day_end, b))
        if a_clamped > cursor:
            pct = (a_clamped - cursor) * 100.0 / span
            segments.append(f"<div class='timeline-seg-busy' style='width:{pct:.2f}%'></div>")
        if b_clamped > a_clamped:
            pct = (b_clamped - a_clamped) * 100.0 / span
            segments.append(f"<div class='timeline-seg-free' style='width:{pct:.2f}%'></div>")
        cursor = max(cursor, b_clamped)
    if cursor < day_end:
        pct = (day_end - cursor) * 100.0 / span
        segments.append(f"<div class='timeline-seg-busy' style='width:{pct:.2f}%'></div>")
    if not segments:
        segments.append("<div class='timeline-seg-busy' style='width:100%'></div>")

    return (
        f"<div class='timeline-bar'>{''.join(segments)}</div>"
        f"<div class='timeline-ticks'><span>{clock(day_start)}</span><span>{clock(day_end)}</span></div>"
    )


def show_free_time(user: dict, planning_page=None):
    tz_name = st.session_state.get("timezone")
    today_label = next_day_infos(1, tz_name)[0]["label"]

    page_header(
        "⏰ ساعت‌های آزاد",
        "بازه‌های خالی هر روز را روی خط زمانی ببین تا راحت‌تر برنامه‌ریزی کنی.",
    )

    with st.container(border=True, key="ft_controls"):
        c_days, c_start, c_end = st.columns([1.8, 1, 1])
        count = c_days.slider("چند روز آینده؟", 1, 30, 7)
        start = c_start.time_input("شروع روز", time(8, 0))
        end = c_end.time_input("پایان روز", time(23, 0))

    if start >= end:
        st.warning("پایان روز باید بعد از شروع آن باشد.")
        return

    day_start = start.hour * 60 + start.minute
    day_end = end.hour * 60 + end.minute

    result = build_free_time_graph().invoke({
        "user_id": user["id"],
        "days_count": count,
        "day_start": day_start,
        "day_end": day_end,
        "timezone": tz_name,
    })["result"]

    totals = [sum(b - a for a, b in day["free"]) for day in result]
    total_all = sum(totals)
    avg_daily = round(total_all / max(1, len(totals)))
    best_idx = max(range(len(totals)), key=lambda i: totals[i]) if totals else 0
    best_day_label = result[best_idx]["label"].split(" ")[0] if result else "-"
    best_day_val = format_duration(totals[best_idx]) if totals else "-"

    k1, k2, k3 = st.columns(3)
    k1.markdown(kpi_card("مجموع وقت آزاد", format_duration(total_all), f"در {fa_digits(len(result))} روز آینده", "success"), unsafe_allow_html=True)
    k2.markdown(kpi_card("میانگین روزانه", format_duration(avg_daily), f"از {clock(day_start)} تا {clock(day_end)}", "accent"), unsafe_allow_html=True)
    k3.markdown(kpi_card("آزادترین روز", best_day_label, best_day_val, "warning"), unsafe_allow_html=True)

    st.markdown(
        "<div class='timeline-legend'>"
        "<span><span class='legend-dot free'></span>زمان آزاد</span>"
        "<span><span class='legend-dot busy'></span>زمان پر</span>"
        "</div>",
        unsafe_allow_html=True,
    )

    for idx, day in enumerate(result):
        if idx % 2 == 0:
            cols = st.columns(2)
        total = totals[idx]
        is_today = day["label"] == today_label
        badge_tone = "success" if total >= 120 else ("warning" if total > 0 else "danger")
        today_pill = "<span class='pill pill-accent'>امروز</span>" if is_today else ""

        with cols[idx % 2].container(border=True, key=f"ft_day_{idx}"):
            st.markdown(
                f"<div class='ft-head' dir='rtl'>"
                f"<span class='ft-title'>{html.escape(day['label'])}</span>"
                f"<span class='plan-day-badges'>{today_pill}"
                f"<span class='pill pill-{badge_tone}'>{format_duration(total)}</span>"
                f"</span></div>"
                f"{_build_timeline_html(day['free'], day_start, day_end)}",
                unsafe_allow_html=True,
            )
            if day["free"]:
                chips = "".join(
                    f"<div class='slot-chip'>"
                    f"<span class='slot-time'>از <bdi dir='ltr'>{clock(a)}</bdi> تا <bdi dir='ltr'>{clock(b)}</bdi></span>"
                    f"<span class='slot-dur'>({format_duration(b - a)})</span>"
                    f"</div>"
                    for a, b in day["free"]
                )
                st.markdown(f"<div class='slot-list' dir='rtl'>{chips}</div>", unsafe_allow_html=True)
            else:
                st.markdown("<span class='pill pill-danger'>در این بازه وقت آزادی نداری</span>", unsafe_allow_html=True)

            if day["unknown"]:
                st.caption("ساعت این کارها مشخص نبود: " + "، ".join(day["unknown"]))
