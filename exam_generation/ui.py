from uuid import uuid4

import streamlit as st

from exam_generation import store
from exam_generation.explain import explain
from exam_generation.graph import build_exam_graph
from exam_generation.reader import read_file, shorten
from ui.rtl import rich

LETTERS = ["الف", "ب", "ج", "د"]


def _html(body: str):
    st.html(f"<div class='qa'>{body}</div>")


def _question(number, q, show_answer=False):
    head = (f"<div class='qa-head'><span class='pill num'>سؤال {number}</span>"
            f"<span class='pill'>{q['kind']}</span>"
            f"<span class='pill {q['difficulty']}'>{q['difficulty']}</span>"
            f"<span class='pill'>{q['points']:g} نمره</span></div>")
    options = ""
    if q["kind"] == "تستی":
        for index, (letter, option) in enumerate(zip(LETTERS, q["options"])):
            mark = " correct" if show_answer and index == q["correct_index"] else ""
            options += f"<div class='option{mark}'><b>{letter})</b>{rich(option)}</div>"
    answer = f"<p><b>پاسخ:</b></p>{rich(q['answer'])}" if show_answer else ""
    _html(head + rich(q["text"]) + options + answer)


def show_exam_generation(user: dict):
    exam = st.session_state.get("exam")
    if exam:  # بعد از طرح سؤال، فقط سؤال‌ها دیده می‌شوند
        st.html("<h2 dir='rtl' style='text-align:center;width:100%'>سؤال‌ها</h2>")
        st.button("➕ آزمون جدید", key="new_exam", on_click=st.session_state.pop, args=("exam", None))
        _show(user, exam)
        _chat(user, exam)
    else:
        st.header(" تولید سؤال امتحان")
        _form(user)
    _preferences(user)


def _form(user: dict):
    with st.form("exam_form"):
        topic = st.text_input("درس یا مطلب", placeholder="مثلاً: نرمال‌سازی در پایگاه داده")
        reference = st.text_input("اسم کتاب یا مقاله (اختیاری)")
        file = st.file_uploader("جزوه یا فایل (اختیاری)", type=["pdf", "docx", "txt"])
        use_sources = st.checkbox(" جست‌وجوی منابع علمی", value=True)
        first, second, third = st.columns(3)
        kind = first.selectbox("نوع سؤال", ["تستی", "تشریحی", "ترکیبی"])
        difficulty = second.selectbox("میزان سختی", ["آسان", "متوسط", "سخت", "ترکیبی"], index=1)
        count = third.number_input("تعداد", min_value=1, max_value=10, value=5)
        submitted = st.form_submit_button("طرح سؤال ✨", type="primary")

    if submitted:
        _create(user, topic.strip(), reference.strip(), file, kind, difficulty, int(count), use_sources)


def _create(user, topic, reference, file, kind, difficulty, count, use_sources):
    if not (topic or reference or file):
        st.warning("موضوع، اسم کتاب یا یک فایل بدهید")
        return
    st.session_state.pop("exam", None)
    try:
        with st.spinner("در حال طرح سؤال..."):
            pages, cut = shorten(read_file(file.name, file.getvalue())) if file else ([], False)
            state = {"topic": topic, "reference": reference, "pages": pages,
                     "kind": kind, "difficulty": difficulty, "count": count,
                     "preferences": store.get_preferences(user["id"]),
                     "use_sources": use_sources, "sources": []}
            result = build_exam_graph().invoke(state)
            state.update(pages=result["pages"], sources=result.get("sources", []))
    except Exception as error:
        st.error(f"خطا: {error}")
        return
    if not result["questions"]:
        st.error("سؤال معتبری ساخته نشد. دوباره امتحان کن")
        return
    st.session_state["exam"] = {
        "questions": result["questions"], "asked": count, "cut": cut,
        "state": state, "chat": [], "version": uuid4().hex,
        "file": file.name if file else "", "reference": reference}
    st.rerun()


def _show(user, exam):
    questions = exam["questions"]
    if exam["cut"]:
        st.info("فایل طولانی بود و سؤال‌ها فقط از بخش‌هایی از آن طرح شدند")
    if len(questions) < exam["asked"]:
        digits = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
        message = (f"از {exam['asked']} سؤال درخواستی، "
                   f"{len(questions)} سؤال معتبر ساخته شد.").translate(digits)
        st.html("<div dir='rtl' style='text-align:right; background:#FEF3C7; color:#92400E; "
                f"padding:10px 16px; border-radius:12px'>⚠️ {message}</div>")

    question_tab, answer_tab = st.tabs(["سؤال‌ها", "جواب سؤالات"])
    with question_tab:
        for number, q in enumerate(questions, 1):
            with st.container(border=True):
                _question(number, q)
                key = f"pick_{exam['version']}_{number}"
                st.checkbox("⭐ انتخاب این سؤال", key=key,
                            value=store.is_saved(user["id"], q),
                            on_change=_pick, args=(user["id"], q, exam["file"], key))

    with answer_tab:
        for number, q in enumerate(questions, 1):
            with st.container(border=True):
                _question(number, q, show_answer=True)
                _show_source(q, exam)
                _explanation(q, exam, f"explain_{exam['version']}_{number}")


def _explanation(q, exam, key):
    if st.button(" توضیح کامل ", key=key):
        try:
            with st.spinner("در حال نوشتن توضیح..."):
                q["explanation"] = explain(q, exam["state"]["pages"])
        except Exception as error:
            st.error(f"خطا: {error}")
    if q.get("explanation"):
        _html(rich(q["explanation"]))


def _show_source(q, exam):
    if q.get("source_url"):
        st.link_button(f"📚 {q['source_title']}", q["source_url"])
        _html(rich(f"«{q['source_quote']}»"))
        st.caption("✅ این جمله در منبع پیدا شد." if q["verified"]
                   else "⚠️ جمله عیناً در منبع پیدا نشد؛ لینک را بررسی کنید")
        return
    if not exam["file"]:
        name = f"«{exam['reference']}» " if exam["reference"] else ""
        st.caption(f"منبع: دانش عمومی مدل {name}تطبیق داده نشده؛ حتماً بررسی کنید.")
        return
    page = f"، صفحه‌ی {q['source_page']}" if exam["file"].lower().endswith(".pdf") else ""
    st.caption(f"منبع: {exam['file']}{page}")
    _html(rich(f"«{q['source_quote']}»"))
    if q["verified"]:
        st.caption("✅ این جمله در فایل پیدا شد.")
    else:
        st.caption("⚠️ این جمله عیناً در فایل پیدا نشد؛ بررسی کنید")


def _pick(user_id, question, file, key):
    if st.session_state[key]:
        store.save_question(user_id, question, file)
    else:
        store.remove_by_text(user_id, question["text"])



def _chat(user, exam):
    st.html("<div dir='rtl' style='text-align:right; font-size:1.1rem; font-weight:600; "
            "margin-top:3rem'>گفت‌وگو  </div>")
    for role, text in exam["chat"]:
        with st.chat_message(role):
            _html(rich(text))
    message = st.chat_input("مثلاً: سؤال ۲ را سخت‌تر کن")
    if not message:
        return

    chat = exam["chat"] + [("user", message)]
    try:
        with st.spinner("در حال بررسی نظر شما..."):
            result = build_exam_graph().invoke({
                **exam["state"], "questions": exam["questions"], "chat": chat,
                "preferences": store.get_preferences(user["id"]),
                     "use_sources": use_sources, "sources": []})
    except Exception as error:
        st.error(f"خطا: {error}")
        return

    reply = result["reply"]
    if result["changed"]:
        if result["questions"]:
            exam.update(questions=result["questions"], asked=len(result["questions"]),
                        version=uuid4().hex)
        else:
            reply = "نتوانستم سؤال معتبر بسازم؛ سؤال‌های قبلی ماندند"
    if result["preference"]:
        store.add_preference(user["id"], result["preference"])
    exam["chat"] = chat + [("assistant", reply)]
    st.rerun()


def _preferences(user):
    saved = store.get_preferences(user["id"])
    if not saved:
        return
    with st.expander("طبق سلیقه‌هایی شما "):
        for text in saved:
            st.text(f"• {text}")
        st.button("فراموش کن", on_click=store.clear_preferences, args=(user["id"],))


def show_selected(user: dict):
    st.header(" سؤال‌های انتخابی⭐")
    rows = store.get_questions(user["id"])
    if not rows:
        st.info("هنوز سؤالی انتخاب نکرده‌اید.")
        return

    show_answers = st.toggle("نمایش جواب‌ها")
    for number, (row_id, q, file) in enumerate(rows, 1):
        with st.container(border=True):
            _question(number, q, show_answer=show_answers)
            if show_answers:
                _show_source(q, {"file": file, "reference": ""})
            st.button("🗑️ حذف", key=f"remove_{row_id}",
                      on_click=store.remove, args=(user["id"], row_id))
