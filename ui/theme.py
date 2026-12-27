import base64
import html
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent

LIGHT = (
    "--page:#F7F5FC; "
    "--page-accent:radial-gradient(circle at 12% 8%, rgba(139,124,246,0.14), transparent 38%), "
    "radial-gradient(circle at 88% 12%, rgba(16,185,129,0.08), transparent 34%); "
    "--card:#FFFFFF; "
    "--card-elevated:#FFFFFF; "
    "--field:#F3F1FA; "
    "--field-hover:#ECE8F8; "
    "--border:rgba(21,21,58,0.10); "
    "--border-strong:rgba(124,106,239,0.36); "
    "--toggle-off-bg:#D5D0E6; "
    "--toggle-off-border:rgba(21,21,58,0.20); "
    "--text:#181833; "
    "--muted:#646484; "
    "--accent:#7C6AEF; "
    "--accent-hover:#6B57EA; "
    "--accent-soft:rgba(124,106,239,0.12); "
    "--success:#0F9D7A; "
    "--success-soft:rgba(15,157,122,0.12); "
    "--warning:#C67D14; "
    "--warning-soft:rgba(245,158,11,0.14); "
    "--danger:#DC4C64; "
    "--danger-soft:rgba(220,76,100,0.12); "
    "--visual-bg:linear-gradient(145deg, #F3F0FF 0%, #ECE8FE 100%); "
    "--visual-bg-soon:linear-gradient(145deg, #F4F3F8 0%, #ECEBF2 100%); "
    "--busy-seg:rgba(124,106,239,0.42); "
    "--free-seg:linear-gradient(90deg, #10B981, #34D399); "
    "--track-bg:#E8E5F4; "
    "--shadow-sm:0 2px 10px rgba(24,24,51,0.04); "
    "--shadow-md:0 10px 28px rgba(24,24,51,0.07); "
    "--shadow-lg:0 18px 42px rgba(107,87,234,0.16);"
)

DARK = (
    "--page:#0F1020; "
    "--page-accent:radial-gradient(circle at 12% 8%, rgba(167,139,250,0.18), transparent 40%), "
    "radial-gradient(circle at 88% 12%, rgba(52,211,153,0.09), transparent 34%); "
    "--card:#181930; "
    "--card-elevated:#222444; "
    "--field:#13152A; "
    "--field-hover:#1E203E; "
    "--border:rgba(240,238,248,0.16); "
    "--border-strong:rgba(167,139,250,0.52); "
    "--toggle-off-bg:rgba(241,239,250,0.22); "
    "--toggle-off-border:rgba(241,239,250,0.34); "
    "--text:#F1EFFA; "
    "--muted:#A8A6C7; "
    "--accent:#A78BFA; "
    "--accent-hover:#B8A1FC; "
    "--accent-soft:rgba(167,139,250,0.20); "
    "--success:#34D399; "
    "--success-soft:rgba(52,211,153,0.18); "
    "--warning:#FBBF24; "
    "--warning-soft:rgba(251,191,36,0.18); "
    "--danger:#FB7185; "
    "--danger-soft:rgba(251,113,133,0.18); "
    "--visual-bg:linear-gradient(145deg, rgba(167,139,250,0.16) 0%, rgba(107,122,237,0.12) 100%); "
    "--visual-bg-soon:linear-gradient(145deg, rgba(241,239,250,0.07) 0%, rgba(241,239,250,0.03) 100%); "
    "--busy-seg:rgba(167,139,250,0.48); "
    "--free-seg:linear-gradient(90deg, #10B981, #34D399); "
    "--track-bg:rgba(241,239,250,0.11); "
    "--shadow-sm:0 2px 10px rgba(0,0,0,0.24); "
    "--shadow-md:0 12px 30px rgba(0,0,0,0.36); "
    "--shadow-lg:0 20px 44px rgba(0,0,0,0.50);"
)

MIME_TYPES = {
    ".svg": "svg+xml",
    ".png": "png",
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".webp": "webp",
}

_PERSIAN_TRANS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa_digits(value: object) -> str:
    return str(value).translate(_PERSIAN_TRANS)


def format_duration(minutes: int) -> str:
    minutes = max(0, int(minutes))
    hours, mins = divmod(minutes, 60)
    if hours and mins:
        return f"{fa_digits(hours)} ساعت و {fa_digits(mins)} دقیقه"
    if hours:
        return f"{fa_digits(hours)} ساعت"
    return f"{fa_digits(mins)} دقیقه"


def is_dark_mode() -> bool:
    if "dark_mode_pref" in st.session_state:
        return bool(st.session_state["dark_mode_pref"])
    return bool(st.session_state.get("dark_mode", False))


def sync_dark_mode() -> None:
    st.session_state["dark_mode_pref"] = bool(st.session_state.get("dark_mode_widget", False))


def render_dark_toggle(container=None, key: str = "dark_mode_widget") -> None:
    current = is_dark_mode()
    st.session_state["dark_mode_pref"] = current
    st.session_state[key] = current
    target = container if container is not None else st
    target.toggle("🌙 حالت تاریک", key=key, on_change=lambda: st.session_state.__setitem__("dark_mode_pref", bool(st.session_state.get(key, False))))


FONT_LINK = (
    "<link rel='preconnect' href='https://fonts.googleapis.com'>"
    "<link rel='preconnect' href='https://fonts.gstatic.com' crossorigin>"
    "<link href='https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800&display=swap' rel='stylesheet'>"
)


def apply_theme() -> None:
    dark = is_dark_mode()
    colors = DARK if dark else LIGHT
    color_scheme = "dark" if dark else "light"
    # Load rtl.css first so style.css tokens, widgets, and responsive overrides win
    css = "\n".join((HERE / name).read_text(encoding="utf-8") for name in ("rtl.css", "style.css"))
    # Keep <link> and <style> separate so CommonMark parses <style> as a Type-1 raw HTML block
    st.markdown(FONT_LINK, unsafe_allow_html=True)
    st.markdown(
        f"<style>:root {{{colors} color-scheme:{color_scheme};}}\n{css}</style>",
        unsafe_allow_html=True,
    )


def data_uri(name: str) -> str:
    path = HERE / "assets" / name
    kind = MIME_TYPES.get(path.suffix.lower(), "octet-stream")
    return f"data:image/{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


def brand(subtitle: str) -> None:
    safe_subtitle = html.escape(subtitle)
    st.markdown(
        f"<div class='brand'>"
        f"<div class='brand-logo-wrap'><img src='{data_uri('logo.svg')}' alt='logo'></div>"
        f"<div class='brand-eyebrow'>PERSONAL ASSISTANT</div>"
        f"<h2>دستیار هوشمند</h2>"
        f"<p>{safe_subtitle}</p>"
        f"</div>",
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str = "", badge: str = "") -> None:
    badge_html = f"<div class='hero-badge'>{html.escape(badge)}</div>" if badge else ""
    sub_html = f"<p class='page-head-sub'>{html.escape(subtitle)}</p>" if subtitle else ""
    st.markdown(
        f"<div class='page-head' dir='rtl'>"
        f"{badge_html}"
        f"<h1 class='page-head-title'>{html.escape(title)}</h1>"
        f"{sub_html}"
        f"</div>",
        unsafe_allow_html=True,
    )


def section_heading(title: str, subtitle: str = "", badge: str = "") -> None:
    badge_html = f"<span class='section-pill'>{html.escape(badge)}</span>" if badge else ""
    sub_html = f"<p class='section-sub'>{html.escape(subtitle)}</p>" if subtitle else ""
    st.markdown(
        f"<div class='section-head' dir='rtl'>"
        f"<div class='section-title-row'><h3>{html.escape(title)}</h3>{badge_html}</div>"
        f"{sub_html}"
        f"</div>",
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, hint: str = "", tone: str = "accent") -> str:
    safe_label = html.escape(label)
    safe_value = html.escape(value)
    hint_html = f"<div class='kpi-hint'>{html.escape(hint)}</div>" if hint else ""
    return (
        f"<div class='kpi-card tone-{html.escape(tone)}' dir='rtl'>"
        f"<div class='kpi-bar'></div>"
        f"<div class='kpi-label'>{safe_label}</div>"
        f"<div class='kpi-value'>{safe_value}</div>"
        f"{hint_html}"
        f"</div>"
    )


def empty_state(icon: str, title: str, subtitle: str, image: str | None = None) -> None:
    if image:
        visual = f"<div class='empty-visual'><img src='{data_uri(image)}' alt=''></div>"
    else:
        visual = f"<div class='empty-icon'>{html.escape(icon)}</div>"
    st.markdown(
        f"<div class='empty-state' dir='rtl'>"
        f"{visual}"
        f"<h3>{html.escape(title)}</h3>"
        f"<p>{html.escape(subtitle)}</p>"
        f"</div>",
        unsafe_allow_html=True,
    )


def ltr_badge(text: str, tone: str = "accent") -> str:
    return f"<bdi dir='ltr' class='pill pill-{html.escape(tone)} ltr'>\u2066{html.escape(text)}\u2069</bdi>"
