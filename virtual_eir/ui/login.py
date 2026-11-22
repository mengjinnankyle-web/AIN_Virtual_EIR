"""Sign-in. Demo: pick an account. Production: University of Rochester sign-in (NetID)."""
import base64
from pathlib import Path

import streamlit as st

from eir.access import Role
from ui import state

ROLE_LABEL = {Role.FOUNDER: "Founder", Role.STAFF: "AIN staff"}
ASSETS = Path(__file__).parent / "assets" / "login"


def _image_uri(name: str, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode((ASSETS / name).read_bytes()).decode("ascii")


def render() -> None:
    css = (Path(__file__).parent / "login.css").read_text(encoding="utf-8")
    photo = _image_uri("rush-rhees.jpg", "image/jpeg")
    logo = _image_uri("rochester-logo.png", "image/png")
    st.markdown(f"<style>{css.replace('CAMPUS_IMAGE_URI', photo)}</style>", unsafe_allow_html=True)
    with st.container(key="login_page"):
        left, right = st.columns([3, 2], gap=None)
        with left:
            st.markdown(
                '<section class="login-hero">'
                '<div class="login-brand">'
                f'<img src="{logo}" alt="University of Rochester">'
                '<div class="login-center"><strong>AIN Center</strong>'
                '<span>for Entrepreneurship and Innovation</span></div></div>'
                '<div class="login-intro"><div class="login-accent"></div>'
                '<h1>Virtual EIR</h1><p>AI guidance for student ventures.</p></div>'
                '<div class="login-ribbon" aria-hidden="true"></div></section>',
                unsafe_allow_html=True,
            )
        with right, st.container(key="login_form"):
            st.markdown('<div class="login-heading"><h2>Sign in</h2>'
                        '<div class="login-accent"></div>'
                        '<p>Access your venture workspace.</p></div>', unsafe_allow_html=True)
            accounts = state.accounts()
            chosen = st.selectbox("Account (demo)", [a.id for a in accounts],
                                  format_func=lambda i: next(f"{a.name} · {ROLE_LABEL[a.role]}"
                                                            for a in accounts if a.id == i))
            st.button("Sign in", type="primary", use_container_width=True, icon=":material/arrow_forward:",
                      on_click=state.sign_in, args=(chosen,))
