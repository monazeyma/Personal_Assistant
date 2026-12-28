import streamlit as st

from auth.ui import account_menu, require_login
from daily_planning.ui import show_daily_planning
from my_plan.ui import show_my_plan
from free_time.ui import show_free_time
from ui.theme import apply_theme, data_uri
from exam_generation.ui import show_exam_generation, show_selected


st.set_page_config(page_title="personal_assistant", page_icon="ui/assets/logo.svg",
                   layout="wide", initial_sidebar_state="collapsed")
apply_theme()

user = require_login()



def home():
  st.markdown(
      f"""
        <div style='width: 100%; text-align: center; margin-bottom: 1.5rem;'>
            <h1 style='text-align: center; margin-bottom: 0.5rem;'>درود {user['username']}</h1>
            <p style='text-align: center; font-size: 1.1rem;'>چه کاری می‌تونم برات انجام بدم؟</p>
        </div>
        """,
      unsafe_allow_html=True,
  )
  for start in (0, 3):
        for column, (page, text, image, ready) in zip(st.columns(3), CARDS[start:start + 3]):
            with column.container(border=True, key=f"card_{page.url_path}"):
                if image.endswith((".jpg", ".jpeg", ".png", ".webp")):
                    visual = f"<div class='visual photo' style='background-image:url({data_uri(image)})'></div>"
                elif image.endswith(".svg"):
                    visual = f"<div class='visual icon' style='background-image:url({data_uri(image)})'></div>"
                else:
                    visual = f"<div class='visual emoji'>{image}</div>"

                badge = "" if ready else " <span class='badge'>به‌زودی</span>"
                st.markdown(visual, unsafe_allow_html=True)
                st.subheader(page.title)
                st.markdown(text + badge, unsafe_allow_html=True)

                if st.button(page.title, key=f"open_{page.url_path}"):
                    st.switch_page(page)


def planning():
    show_daily_planning(user)


def my_plan():
    show_my_plan(user)

def free_time():
    show_free_time(user)

def exam():
    show_exam_generation(user)


def selected():
    show_selected(user)


selected_page = st.Page(selected, title="سؤال‌های انتخابی", icon="⭐",
                        url_path="selected-questions")

def coming_soon(title):
    def page():
        st.header(title)
        st.info("این بخش به‌زودی ساخته می‌شود 🚧")
    return page

st.logo("ui/assets/logo.svg", icon_image="ui/assets/logo.svg")
home_page = st.Page(home, title="خانه", icon="🏠", default=True)
plan_page = st.Page(my_plan, title="برنامه من", icon="📋", url_path="my-plan")

def soon(title, icon, path):
    return st.Page(coming_soon(title), title=title, icon=icon, url_path=path)

free_page = st.Page(free_time, title="ساعت‌های آزاد", icon="⏰", url_path="free-time")

CARDS = [
    (st.Page(planning, title="برنامه‌ریزی روزانه", icon="🗓️",   url_path="planning", visibility="hidden"),
     "روزت را با زمان‌بندی منظم کن.", "daily_planing.png", True),
    (soon("جست‌وجوی محصول", "🛍️", "products"), "محصول مناسب را پیدا و مقایسه کن.", "shoping.png", False),
    (soon("جست‌وجوی رستوران", "🍽️", "restaurants"), "بر اساس مکان، بودجه و نوع غذا.", "resturant.png", False),
    (st.Page(exam, title="تولید سؤال امتحان", icon="📝", url_path="exam"),
     "سؤال تمرینی از درس و جزوه.", "answer.png", True),
    (soon("تصحیح پاسخ امتحان", "✅", "grading"), "اشتباهات و نمره بر اساس بارم.", "question.png", False),
]
pages = [card[0] for card in CARDS]


navigation = st.navigation({
    "اصلی": [home_page, plan_page, free_page] + pages[:3],
     "تحصیلی": pages[3:] + [selected_page],
})
st.sidebar.toggle("🌙 حالت تاریک", key="dark_mode")
account_menu(user)
navigation.run()
