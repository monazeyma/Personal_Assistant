from itertools import groupby

import streamlit as st

from my_plan import store

COLORS = ["#6C5CE7", "#00A884", "#E17055", "#0984E3", "#D63063", "#B7791F", "#00838F"]


def _toggle(user_id, task_id):
    store.set_done(user_id, task_id, st.session_state[f"done_{task_id}"])


def show_my_plan(user: dict):
    st.header("📋 برنامه من")
    tasks = store.get_tasks(user["id"])
    if not tasks:
        st.info("هنوز برنامه‌ای نداری. از بخش «برنامه‌ریزی» بساز.")
        return

    done = sum(t["done"] for t in tasks)
    st.progress(done / len(tasks), text=f"{done} از {len(tasks)} کار انجام شده")
    st.button("🧹 حذف همه‌ی انجام‌شده‌ها", disabled=not done,
              on_click=store.delete_done, args=(user["id"],))

    days = [list(group) for _, group in groupby(tasks, key=lambda t: t["day"])]
    for index, day_tasks in enumerate(days):
        if index % 3 == 0:      
            columns = st.columns(3)
        with columns[index % 3].container(border=True):
            color = COLORS[index % len(COLORS)]
            st.html(f"<div dir='rtl' style='background:{color};color:#fff;padding:10px;"
                    f"border-radius:10px;text-align:center'><b>{day_tasks[0]['label']}</b></div>")
            for t in day_tasks:
                check, remove = st.columns([5, 1])
                text = f"{t['task']}  \n:gray[{t['time']}]"
                if t["done"]:
                    text = f"~~{t['task']}~~  \n:gray[{t['time']}]"
                check.checkbox(text, value=bool(t["done"]), key=f"done_{t['id']}",
                               on_change=_toggle, args=(user["id"], t["id"]))
                remove.button("🗑️", key=f"delete_{t['id']}",
                              on_click=store.delete_task, args=(user["id"], t["id"]))
