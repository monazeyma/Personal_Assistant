import base64
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
LIGHT = "--page:#FDFBF7; --card:#FFFFFF; --field:#F9F5ED; --text:#15153A; --accent:#8B7CF6;"
DARK = "--page:#12121F; --card:#1C1C32; --field:#23233A; --text:#F0EEF8; --accent:#A78BFA;"


def apply_theme() -> None:
    colors = DARK if st.session_state.get("dark_mode") else LIGHT
    css = "".join((HERE / name).read_text(encoding="utf-8") for name in ("style.css", "rtl.css"))
    st.markdown(f"<style>:root {{{colors}}}\n{css}</style>", unsafe_allow_html=True)


def data_uri(name: str) -> str:
    path = HERE / "assets" / name
    kind = "svg+xml" if path.suffix == ".svg" else "jpeg"
    return f"data:image/{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


def brand(subtitle: str) -> None:
    st.markdown(
        f"<div class='brand'><img src='{data_uri('logo.svg')}'><h2>Personal_assistant</h2>"
        f"<p>{subtitle}</p></div>",
        unsafe_allow_html=True,
    )
