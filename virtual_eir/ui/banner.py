"""One persistent brand banner for the project directory and every workspace page."""
import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st
from ui import state

@lru_cache
def _logo() -> str:
    # Render the source bitmap directly at the browser's device resolution,
    # avoiding an intermediate filtered SVG rasterization.
    source = (Path(__file__).parent / "assets/login/rochester-logo.png").read_bytes()
    return "data:image/png;base64," + base64.b64encode(source).decode("ascii")


def render(account) -> None:
    with st.container(key="workspace_banner"):
        brand, profile = st.columns([9, 1], vertical_alignment="center")
        brand.markdown(
            '<div class="workspace-brand">'
            f'<img src="{_logo()}" alt="University of Rochester">'
            '<div><strong>AIN Center</strong><span>Virtual Entrepreneur in Residence</span></div></div>',
            unsafe_allow_html=True)
        if account:
            with profile.popover("".join(part[0] for part in account.name.split()[:2]), width="stretch"):
                st.write(account.name)
                st.button("Sign out", key="banner_sign_out", on_click=state.sign_out)


