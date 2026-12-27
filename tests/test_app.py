import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from app import dates
from auth import security, service
from daily_planning.graph import build_planner_graph
from daily_planning.nodes import MAX_RETRIES, validate_plan
from daily_planning.schemas import Day, Item, Plan
from free_time.graph import build_free_time_graph
from free_time.logic import free_slots, has_reversed_range, normalize_time_range, parse_range
from my_plan import store
from ui.rtl import rich
from ui.theme import data_uri, fa_digits, format_duration, kpi_card, ltr_badge


class TestSecurity(unittest.TestCase):
    def test_scrypt_hash_and_check(self):
        hashed = security.hash_password("Strong_Pass1")
        self.assertIn(":", hashed)
        self.assertTrue(security.check_password("Strong_Pass1", hashed))
        self.assertFalse(security.check_password("Wrong_Pass1", hashed))

    def test_malformed_stored_hash_is_safe(self):
        self.assertFalse(security.check_password("abc", "no-colon-here"))
        self.assertFalse(security.check_password("abc", "nothex:alsobad"))
        self.assertFalse(security.check_password("abc", ":deadbeef"))

    def test_email_validation_is_anchored(self):
        self.assertTrue(security.is_valid_email("user@example.com"))
        self.assertTrue(security.is_valid_email("  user.name+1@sub.example.ir  "))
        self.assertFalse(security.is_valid_email("a@b"))
        self.assertFalse(security.is_valid_email("not-an-email"))
        self.assertFalse(security.is_valid_email("bad user@example.com"))
        self.assertFalse(security.is_valid_email("user@example.com extra"))

    def test_password_error(self):
        self.assertIsNone(security.password_error("Good_Pass1"))
        self.assertIsNone(security.password_error("Good@Pass"))
        self.assertIsNotNone(security.password_error("short_A"))
        self.assertIsNotNone(security.password_error("alllower_1"))
        self.assertIsNotNone(security.password_error("ALLUPPER_1"))
        self.assertIsNotNone(security.password_error("NoSymbol123"))


class TestAuthService(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmpdir.name) / "test_users.db")
        self.env_patch = patch.dict(
            os.environ,
            {"DB_PATH": self.db_path, "ADMIN_KEY": "MixEdAdMiN_9"},
            clear=False,
        )
        self.env_patch.start()

    def tearDown(self):
        self.env_patch.stop()
        self.tmpdir.cleanup()

    def test_signup_validation(self):
        with self.assertRaises(service.AuthError):
            service.signup("a", "user@example.com", "Strong_Pass1")
        with self.assertRaises(service.AuthError):
            service.signup("Ali", "a@b", "Strong_Pass1")
        with self.assertRaises(service.AuthError):
            service.signup("Ali", "user@example.com", "1234")

        user = service.signup("Ali", "Ali@Example.com", "Strong_Pass1")
        self.assertEqual(user["username"], "Ali")
        self.assertFalse(user["is_admin"])

        with self.assertRaises(service.AuthError):
            service.signup("Ali", "other@example.com", "Strong_Pass1")

    def test_lockout_and_reset_on_success(self):
        service.signup("Sara", "sara@example.com", "Strong_Pass1")

        # 4 failed attempts should not lock yet
        for _ in range(4):
            with self.assertRaises(service.AuthError) as ctx:
                service.login("sara@example.com", "Wrong_Pass1")
            self.assertIn("اشتباه", str(ctx.exception))

        # Successful login resets counter
        logged_in = service.login("sara@example.com", "Strong_Pass1")
        self.assertEqual(logged_in["username"], "Sara")

        # 5 failed attempts lock the account
        for _ in range(5):
            with self.assertRaises(service.AuthError):
                service.login("sara@example.com", "Wrong_Pass1")

        # Even correct password is blocked while locked
        with self.assertRaises(service.AuthError) as ctx:
            service.login("sara@example.com", "Strong_Pass1")
        self.assertIn("قفل", str(ctx.exception))

    def test_change_password_enforces_strength(self):
        user = service.signup("Mina", "mina@example.com", "Strong_Pass1")
        with self.assertRaises(service.AuthError):
            service.change_password(user["id"], "Strong_Pass1", "1234")
        service.change_password(user["id"], "Strong_Pass1", "NewStrong@2")
        self.assertEqual(service.login("mina@example.com", "NewStrong@2")["id"], user["id"])

    def test_admin_login_mixed_case_key(self):
        admin = service.login("MixEdAdMiN_9", "MixEdAdMiN_9")
        self.assertTrue(admin["is_admin"])
        with self.assertRaises(service.AuthError):
            service.login("mixedadmin_9", "MixEdAdMiN_9")


class TestDates(unittest.TestCase):
    def test_next_day_infos_and_extract_iso(self):
        infos = dates.next_day_infos(3, tz_name="Asia/Tehran")
        self.assertEqual(len(infos), 3)
        for info in infos:
            self.assertEqual(dates.extract_iso_date(info["label"]), info["iso"])

    def test_timezone_env_and_invalid_fallback(self):
        with patch.dict(os.environ, {"TIMEZONE": "Europe/London"}, clear=False):
            self.assertEqual(str(dates.get_timezone()), "Europe/London")
        self.assertEqual(str(dates.get_timezone("Invalid/Zone_Name")), dates.DEFAULT_TIMEZONE)


class TestFreeTime(unittest.TestCase):
    def test_parse_range_persian_and_validation(self):
        self.assertEqual(parse_range("۰۹:۰۰ - ۱۰:۳۰"), (540, 630))
        self.assertEqual(parse_range("9:05 - 11:00"), (545, 660))
        self.assertEqual(parse_range("23:00 - 00:00"), (1380, 1440))
        self.assertIsNone(parse_range("99:99 - 10:00"))
        self.assertIsNone(parse_range("10:60 - 11:00"))
        self.assertIsNone(parse_range("10:00 - 25:00"))
        self.assertIsNone(parse_range("بدون ساعت"))

    def test_reversed_range_and_normalize(self):
        self.assertTrue(has_reversed_range("14:00 - 13:00"))
        self.assertFalse(has_reversed_range("23:00 - 00:00"))
        self.assertEqual(normalize_time_range("۹:۰۵ - ۱۰:۳۰"), "09:05 - 10:30")
        self.assertEqual(normalize_time_range("14:00 - 13:00"), "14:00 - 13:00")

    def test_free_slots_overlap_and_clamping(self):
        busy = [(480, 600), (540, 660), (900, 1020), (1320, 1500)]
        self.assertEqual(free_slots(busy, 540, 1380), [(660, 900), (1020, 1320)])

    def test_free_time_graph_with_iso(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "ft.db")
            with patch.dict(os.environ, {"DB_PATH": db_path}, clear=False):
                infos = dates.next_day_infos(1, tz_name="Asia/Tehran")
                store.save_plan(
                    1,
                    [
                        {
                            "iso": infos[0]["iso"],
                            "date": "عنوان بدون تاریخ میلادی",
                            "items": [
                                {"time": "09:00 - 10:00", "task": "جلسه"},
                                {"time": "نامشخص", "task": "خرید"},
                            ],
                        }
                    ],
                )
                result = build_free_time_graph().invoke(
                    {
                        "user_id": 1,
                        "days_count": 1,
                        "day_start": 8 * 60,
                        "day_end": 12 * 60,
                        "timezone": "Asia/Tehran",
                    }
                )["result"]
                self.assertEqual(result[0]["free"], [(480, 540), (600, 720)])
                self.assertEqual(result[0]["unknown"], ["خرید"])


class TestMyPlanStore(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmpdir.name) / "plan.db")
        self.env_patch = patch.dict(os.environ, {"DB_PATH": self.db_path}, clear=False)
        self.env_patch.start()

    def tearDown(self):
        self.env_patch.stop()
        self.tmpdir.cleanup()

    def test_save_dedup_sort_filter_and_mutations(self):
        days = [
            {
                "iso": "2026-12-26",
                "date": "شنبه ۱۴۰۵/۱۰/۰۵ (2026-12-26)",
                "items": [{"time": "10:00 - 11:00", "task": "دیروز"}],
            },
            {
                "iso": "2026-12-27",
                "date": "یکشنبه ۱۴۰۵/۱۰/۰۶ (2026-12-27)",
                "items": [
                    {"time": "10:00 - 11:00", "task": "کار دوم"},
                    {"time": "9:00 - 9:45", "task": "کار اول"},
                    {"time": "09:00 - 09:45", "task": "کار اول"},  # duplicate after normalize
                    {"time": "نامشخص", "task": "کار بدون ساعت"},
                ],
            },
        ]
        store.save_plan(7, days)
        all_tasks = store.get_tasks(7)
        self.assertEqual(len(all_tasks), 4)

        today_tasks = store.get_tasks(7, start_day="2026-12-27")
        self.assertEqual([t["task"] for t in today_tasks], ["کار اول", "کار دوم", "کار بدون ساعت"])

        past_tasks = store.get_tasks(7, end_day="2026-12-26")
        self.assertEqual([t["task"] for t in past_tasks], ["دیروز"])

        store.set_done(7, today_tasks[0]["id"], True)
        self.assertEqual(sum(t["done"] for t in store.get_tasks(7)), 1)

        store.delete_done(7)
        self.assertEqual(len(store.get_tasks(7)), 3)

        remaining = store.get_tasks(7)
        store.delete_task(7, remaining[0]["id"])
        self.assertEqual(len(store.get_tasks(7)), 2)


class TestDailyPlanning(unittest.TestCase):
    def test_validate_plan_catches_errors(self):
        day_infos = [
            {"iso": "2026-12-27", "label": "یکشنبه (2026-12-27)"},
            {"iso": "2026-12-28", "label": "دوشنبه (2026-12-28)"},
        ]
        # Wrong day count + empty input check
        res = validate_plan(
            {
                "day_infos": day_infos,
                "day_tasks": ["", ""],
                "general_tasks": "ورزش",
                "days": [{"iso": "2026-12-27", "date": "یکشنبه (2026-12-27)", "items": []}],
            }
        )
        self.assertFalse(res["is_valid"])
        self.assertTrue(any("تعداد روز" in e for e in res["validation_errors"]))
        self.assertTrue(any("خالی" in e for e in res["validation_errors"]))

        # Invalid format, reversed range, internal overlap, existing overlap
        res = validate_plan(
            {
                "day_infos": day_infos[:1],
                "day_tasks": ["درس"],
                "general_tasks": "",
                "existing_ranges": [[(600, 660)]],  # 10:00 - 11:00
                "days": [
                    {
                        "iso": "2026-12-27",
                        "date": "یکشنبه (2026-12-27)",
                        "items": [
                            {"time": "09:00 - 10:30", "task": "مطالعه"},
                            {"time": "10:15 - 11:15", "task": "تمرین"},
                            {"time": "15:00 - 14:00", "task": "معکوس"},
                            {"time": "بدفرمت", "task": "نامعتبر"},
                        ],
                    }
                ],
            }
        )
        self.assertFalse(res["is_valid"])
        joined = "\n".join(res["validation_errors"])
        self.assertIn("تداخل زمانی", joined)
        self.assertIn("از قبل ثبت‌شده", joined)
        self.assertIn("نامعتبر", joined)

    def test_graph_sends_general_tasks_and_retries(self):
        captured_prompts: list[str] = []
        bad_plan = Plan(
            days=[
                Day(
                    items=[
                        Item(time="09:00 - 10:30", task="مطالعه"),
                        Item(time="10:00 - 11:00", task="ورزش"),  # overlaps
                    ]
                )
            ]
        )
        good_plan = Plan(
            days=[
                Day(
                    items=[
                        Item(time="09:00 - 10:30", task="مطالعه"),
                        Item(time="10:30 - 11:30", task="ورزش"),
                    ]
                )
            ]
        )
        mock_llm = MagicMock()

        def fake_invoke(messages):
            captured_prompts.append(messages[1][1])
            return bad_plan if len(captured_prompts) == 1 else good_plan

        mock_llm.invoke.side_effect = fake_invoke

        with patch("daily_planning.nodes.get_structured_llm", return_value=mock_llm):
            result = build_planner_graph().invoke(
                {
                    "name": "Ali",
                    "day_infos": [{"iso": "2026-12-27", "label": "یکشنبه ۱۴۰۵/۱۰/۰۶ (2026-12-27)"}],
                    "day_tasks": ["ورزش"],
                    "general_tasks": "۲ ساعت مطالعه پایتون",
                    "existing": [""],
                    "existing_ranges": [[]],
                    "retry_count": 0,
                    "validation_errors": [],
                }
            )

        self.assertTrue(result["is_valid"])
        self.assertEqual(result["retry_count"], 2)
        self.assertIn("۲ ساعت مطالعه پایتون", captured_prompts[0])
        self.assertIn("خطاهای برنامه قبلی", captured_prompts[1])

    def test_graph_stops_at_max_retries(self):
        always_bad = Plan(
            days=[
                Day(
                    items=[
                        Item(time="09:00 - 10:30", task="الف"),
                        Item(time="10:00 - 11:00", task="ب"),
                    ]
                )
            ]
        )
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = always_bad

        with patch("daily_planning.nodes.get_structured_llm", return_value=mock_llm):
            result = build_planner_graph().invoke(
                {
                    "name": "Ali",
                    "day_infos": [{"iso": "2026-12-27", "label": "یکشنبه ۱۴۰۵/۱۰/۰۶ (2026-12-27)"}],
                    "day_tasks": ["الف و ب"],
                    "general_tasks": "",
                    "existing": [""],
                    "existing_ranges": [[]],
                    "retry_count": 0,
                    "validation_errors": [],
                }
            )

        self.assertFalse(result["is_valid"])
        self.assertEqual(result["retry_count"], MAX_RETRIES)
        self.assertEqual(mock_llm.invoke.call_count, MAX_RETRIES)


class TestTheme(unittest.TestCase):
    def test_data_uri_mime_types(self):
        self.assertTrue(data_uri("logo.svg").startswith("data:image/svg+xml;base64,"))
        self.assertTrue(data_uri("my_plan.svg").startswith("data:image/svg+xml;base64,"))
        self.assertTrue(data_uri("free_time.svg").startswith("data:image/svg+xml;base64,"))
        self.assertTrue(data_uri("question.png").startswith("data:image/png;base64,"))
        self.assertTrue(data_uri("answer.png").startswith("data:image/png;base64,"))

    def test_theme_helpers_and_escaping(self):
        self.assertEqual(fa_digits("12:30"), "۱۲:۳۰")
        self.assertEqual(format_duration(0), "۰ دقیقه")
        self.assertEqual(format_duration(45), "۴۵ دقیقه")
        self.assertEqual(format_duration(120), "۲ ساعت")
        self.assertEqual(format_duration(90), "۱ ساعت و ۳۰ دقیقه")
        card = kpi_card("<script>", "10", "<b>hint</b>", "success")
        self.assertNotIn("<script>", card)
        self.assertIn("&lt;script&gt;", card)
        self.assertIn("dir='ltr'", ltr_badge("09:00 - 10:30"))


class TestUIScreens(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmpdir.name) / "ui_test.db")
        self.env_patch = patch.dict(os.environ, {"DB_PATH": self.db_path}, clear=False)
        self.env_patch.start()
        today_iso = dates.today_date("Asia/Tehran").isoformat()
        store.save_plan(
            42,
            [
                {
                    "iso": today_iso,
                    "date": dates.date_label(dates.today_date("Asia/Tehran")),
                    "items": [
                        {"time": "09:00 - 10:30", "task": "مطالعه پایتون"},
                        {"time": "14:00 - 15:00", "task": "ورزش"},
                    ],
                }
            ],
        )

    def tearDown(self):
        self.env_patch.stop()
        self.tmpdir.cleanup()

    def test_auth_screen_light_and_dark(self):
        from streamlit.testing.v1 import AppTest

        app_path = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")
        at = AppTest.from_file(app_path, default_timeout=15).run()
        self.assertFalse(at.exception, f"Auth light exception: {at.exception}")
        self.assertTrue(len(at.tabs) >= 2)

        at.session_state["dark_mode_pref"] = True
        at.run()
        self.assertFalse(at.exception, f"Auth dark exception: {at.exception}")

    def test_authenticated_home_and_pages(self):
        from streamlit.testing.v1 import AppTest

        app_path = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")
        at = AppTest.from_file(app_path, default_timeout=15)
        at.session_state["user"] = {"id": 42, "username": "تست <b>امن</b>", "is_admin": False}
        at.run()
        self.assertFalse(at.exception, f"Home light exception: {at.exception}")
        home_md = "\n".join(m.value for m in at.markdown)
        self.assertIn("&lt;b&gt;امن&lt;/b&gt;", home_md)
        self.assertNotIn("<b>امن</b>", home_md)

        # Dark mode home
        at.session_state["dark_mode_pref"] = True
        at.run()
        self.assertFalse(at.exception, f"Home dark exception: {at.exception}")

        # Verify removed KPIs, section headings, and sidebar-only cards are absent on Home
        home_md = "\n".join(m.value for m in at.markdown)
        for removed_text in ("کارهای امروز", "پیشرفت برنامه آینده", "وقت آزاد امروز", "ابزارهای فعال"):
            self.assertNotIn(removed_text, home_md)
        button_keys = {b.key for b in at.button}
        self.assertNotIn("open_my-plan", button_keys)
        self.assertNotIn("open_free-time", button_keys)
        for expected_key in ("open_planning", "open_exam", "open_products", "open_restaurants", "open_grading"):
            self.assertIn(expected_key, button_keys)

        # Navigate to Daily Planning, Exam Generation, and Coming Soon via Home cards
        for key in ("open_planning", "open_exam", "open_products"):
            at = AppTest.from_file(app_path, default_timeout=15)
            at.session_state["user"] = {"id": 42, "username": "تست", "is_admin": False}
            at.run()
            self.assertFalse(at.exception)
            at.button(key=key).click().run()
            self.assertFalse(at.exception, f"Page {key} exception: {at.exception}")

        # Still cover sidebar-only pages: My Plan (populated & empty) and Free Time
        def _render_my_plan_populated():
            from my_plan.ui import show_my_plan

            show_my_plan({"id": 42, "username": "تست", "is_admin": False})

        def _render_my_plan_empty():
            from my_plan.ui import show_my_plan

            show_my_plan({"id": 999, "username": "کاربر جدید", "is_admin": False})

        def _render_free_time():
            from free_time.ui import show_free_time

            show_free_time({"id": 42, "username": "تست", "is_admin": False})

        for fn in (_render_my_plan_populated, _render_my_plan_empty, _render_free_time):
            at = AppTest.from_function(fn, default_timeout=15)
            at.run()
            self.assertFalse(at.exception, f"{fn.__name__} exception: {at.exception}")

    def test_selected_questions_and_rtl_rich(self):
        from streamlit.testing.v1 import AppTest

        rendered = rich("مثال: `x = 1` و تابع f(x) <script>")
        self.assertIn("<code dir='ltr'>x = 1</code>", rendered)
        self.assertIn("<bdi dir='ltr'>f(x) &lt;script&gt;</bdi>", rendered)
        self.assertNotIn("<script>", rendered)

        def _render_selected():
            from exam_generation.ui import show_selected

            show_selected({"id": 1, "username": "تست", "is_admin": False})

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "sel.db")
            with patch.dict(os.environ, {"DB_PATH": db_path}, clear=False):
                at = AppTest.from_function(_render_selected)
                at.run()
                self.assertFalse(at.exception, f"show_selected exception: {at.exception}")
                self.assertTrue(len(at.header) >= 1)


if __name__ == "__main__":
    unittest.main()
