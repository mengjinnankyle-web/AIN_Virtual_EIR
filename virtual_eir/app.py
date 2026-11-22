"""AIN Virtual EIR — Streamlit entry point.  Run: streamlit run app.py

Wiring only. Domain logic lives in eir/, screens in ui/. See docs/ARCHITECTURE.md.
Routing: not signed in → login · AIN staff → directory · founder → own ventures → workspace
(top bar: Mentor · Overview · Action Plan, and the ⋯ menu with its dialogs).
"""
import streamlit as st

from eir.access import Role
from ui import banner, lobby, login, menu, staff, state, topbar
from ui.components import inject_css
from ui.pages import BY_TITLE

st.set_page_config(page_title="AIN Virtual EIR", page_icon="🌱", layout="wide", initial_sidebar_state="collapsed")
# Load the same complete styles before any route content is emitted.
s = state.app_state()
route = "login" if not s.account_id else (f"workspace:{s.venture_id}:{s.page}" if s.venture_id else "projects")
inject_css(route)

account = state.account()
ctx = state.context()
if account is not None and account.role != Role.STAFF:
    banner.render(account)
if account is None:
    login.render()
elif account.role == Role.STAFF:
    staff.render(account)
elif ctx is None:
    lobby.render(account)
else:
    if state.app_state().page not in BY_TITLE:
        state.go_to(state.HOME)
    topbar.render(ctx)
    BY_TITLE[state.app_state().page].render(ctx)
    menu.render_dialog(ctx)
