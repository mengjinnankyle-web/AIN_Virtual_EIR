"""Human EIR handoff cards: what the Virtual EIR handed to a human, where it stands, and what came of it.

The team updates the status and records the outcome (with its source); the Virtual EIR is told and builds on it.
Styled like the project directory (ui/referrals.css follows lobby.css).
"""
from __future__ import annotations

from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st

from eir import actions
from eir.models import Referral, ReferralSource, ReferralStatus
from ui import state

STATUSES = list(ReferralStatus)
BADGE = {ReferralStatus.PENDING: "pending", ReferralStatus.CONTACTED: "contacted", ReferralStatus.RESOLVED: "resolved"}


@lru_cache
def _css() -> str:
    return (Path(__file__).parent / "referrals.css").read_text(encoding="utf-8")


def render(ctx: state.PageContext, where: str) -> None:
    """The open handoff cards (and, in the chat, the resolved ones folded). `where` keeps widget keys unique."""
    v = ctx.venture
    open_ = v.open_referrals()
    resolved = [r for r in v.referrals if not r.open]
    if not open_ and not (resolved and where == "chat"):
        return
    st.markdown(f"<style>{_css()}</style>", unsafe_allow_html=True)
    for r in open_:
        _card(ctx, r, where)
    if resolved and where == "chat":
        with st.expander(f"Resolved human EIR handoffs ({len(resolved)})", icon=":material/task_alt:"):
            for r in reversed(resolved):
                st.markdown(_summary_html(r), unsafe_allow_html=True)


def _card(ctx: state.PageContext, r: Referral, where: str) -> None:
    with st.container(border=True, key=f"referral_card_{where}_{r.id}"):
        st.markdown(_body_html(r), unsafe_allow_html=True)
        key = f"ref_{where}_{r.id}"
        status = st.radio("Status", STATUSES, index=STATUSES.index(r.status), format_func=lambda s: s.value,
                          horizontal=True, key=f"{key}_status")
        outcome, source = r.outcome, r.source
        if status != ReferralStatus.PENDING:
            outcome = st.text_area("What the EIR said, or what you decided", value=r.outcome, key=f"{key}_outcome",
                                   placeholder="50/50 with 4-year vesting; Liam goes full time from June.", height=80)
            sources = list(ReferralSource)
            source = st.selectbox("Source", sources, format_func=lambda s: s.value, key=f"{key}_source",
                                  index=sources.index(r.source) if r.source else 0)
        if st.button("Save and tell my Virtual EIR", type="primary", key=f"{key}_save", icon=":material/send:"):
            _save(ctx, r, status, outcome or "", source)


def _save(ctx: state.PageContext, r: Referral, status: ReferralStatus, outcome: str,
          source: ReferralSource | None) -> None:
    if status == ReferralStatus.RESOLVED and not outcome.strip():
        st.error("Add what the EIR said or what you decided first.")
        return
    with st.spinner("Telling your Virtual EIR…"):
        try:
            actions.report_referral(ctx.venture, ctx.coach, ctx.user_id, r.id, status, outcome,
                                    source if outcome.strip() else None, files=ctx.files)
        except Exception as err:  # noqa: BLE001 - the card is saved even if the mentor cannot reply right now
            ctx.save()
            state.flash("error", f"Saved. Your Virtual EIR could not reply right now: {str(err)[:200]}")
        else:
            ctx.save()
            state.flash("success", "Saved. Your Virtual EIR has the update in the chat.")
    st.rerun()


def _steps_html(r: Referral) -> str:
    current = STATUSES.index(r.status)
    parts = []
    for i, s in enumerate(STATUSES):
        cls = "current" if i == current else ("done" if i < current else "")
        if i:
            parts.append('<span class="referral-step-line"></span>')
        parts.append(f'<span class="referral-step {cls}"><b>{i + 1}</b>{escape(s.value)}</span>')
    return f'<div class="referral-steps">{"".join(parts)}</div>'


def _body_html(r: Referral) -> str:
    points = "".join(f"<li>{escape(p)}</li>" for p in r.key_points)
    html = ('<div class="referral-head"><span class="referral-title">Human EIR handoff</span>'
            f'<span class="referral-badge {BADGE[r.status]}">{escape(r.status.value)}</span></div>'
            '<div class="referral-accent"></div>'
            f'<p class="referral-label">Topic</p><p class="referral-topic">{escape(r.topic)}</p>')
    if points:
        html += f'<p class="referral-label">Key points from your Virtual EIR</p><div class="referral-text"><ul>{points}</ul></div>'
    if r.question:
        html += f'<p class="referral-label">Question to bring to the EIR</p><p class="referral-text">{escape(r.question)}</p>'
    return html + _steps_html(r)


def _summary_html(r: Referral) -> str:
    source = f" ({escape(r.source.value)})" if r.source else ""
    return (f'<p class="referral-text"><strong>{escape(r.topic)}</strong> · {escape(r.updated)}</p>'
            f'<div class="referral-outcome">{escape(r.outcome)}{source}</div>')
