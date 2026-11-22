"""One persistent brand banner for the project directory and every workspace page."""
import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st
from ui import state

@lru_cache
def _logo() -> str:
    source = base64.b64encode((Path(__file__).parent / "assets/login/rochester-logo.png").read_bytes()).decode("ascii")
    # Preserve the supplied artwork and brightness, converting the background
    # into alpha inside the image so it never depends on the banner's blend.
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="550" height="136" viewBox="0 0 550 136">'
        '<defs><filter id="white-logo" x="0" y="0" width="100%" height="100%" '
        'color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="'
        '0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  -.2126 -.7152 -.0722 0 1"/>'
        '</filter></defs>'
        f'<image width="550" height="136" href="data:image/png;base64,{source}" filter="url(#white-logo)"/>'
        '</svg>'
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("ascii")).decode("ascii")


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


