"""A founder's projects; creating one in two steps (two questions, then the team picks its lead mentor with the
system's recommendation); and explicit invitation acceptance."""
from __future__ import annotations

from html import escape

import streamlit as st

from eir import access, modes, teams
from eir.cloud import CloudStorageError
from eir.models import BACKGROUNDS, Goal, LeadMode, Stage, Traction, VentureType
from eir.repository import InMemoryRepository
from ui import state
from ui.components import chip, chips, md


def render(account: access.Account) -> None:
    with st.container(key="projects_page"):
        with st.container(key="projects_content"):
            if notice := state.pop_flash("projects"):
                getattr(st, notice[0])(notice[1])
            heading, action = st.columns([4, 1], vertical_alignment="center")
            heading.markdown('<div class="projects-accent"></div><h1>My Projects</h1>'
                             '<p class="projects-subtitle">Manage your Virtual EIR projects, get tailored guidance, '
                             'and make progress on your venture.</p>', unsafe_allow_html=True)
            with action, st.container(key="projects_new"):
                st.button("New Project", icon=":material/add:", type="primary", width="stretch",
                          on_click=state.open_dialog, args=("create_project",))
            with st.container(key="projects_toolbar"):
                label, search = st.columns([3, 2], vertical_alignment="bottom")
                label.markdown('<div class="projects-tab">All Projects</div>', unsafe_allow_html=True)
                query = search.text_input("Search projects", placeholder="Search projects…",
                                          label_visibility="collapsed", key=f"project_search_{account.id}")
            ventures = access.visible_ventures(account, state.repo())
            visible = [v for v in ventures if not query.strip() or query.strip().casefold() in
                       f"{v.name} {v.description}".casefold()]
            if not ventures:
                st.info("Create a project or join one with an invitation code to begin.")
            elif not visible:
                st.info("No projects match your search.")
            for offset in range(0, len(visible), 2):
                for col, v in zip(st.columns(2, gap="medium"), visible[offset:offset + 2]):
                    with col, st.container(border=True, key=f"project_card_{v.id}"):
                        title_col, options_col = st.columns([6, 1])
                        title_col.markdown('<div class="project-card-heading">'
                                           f'<h2>{escape(v.name)}</h2></div>', unsafe_allow_html=True)
                        if access.is_owner(account, v):
                            with options_col.popover("", icon=":material/more_horiz:",
                                                     help="Project options", key=f"project_options_{v.id}", on_change="rerun"):
                                st.button("Delete project", key=f"delete_project_{v.id}",
                                          icon=":material/delete:", on_click=_open_delete,
                                          args=(v.id,), disabled=state.cloud_storage(),
                                          help="Cloud project deletion is not available in this demo."
                                          if state.cloud_storage() else None)
                        owner = v.member_for_account(v.owner_account_id) if v.owner_account_id else None
                        st.caption(f"Owner: {owner.name}" if owner else "Owner: not assigned")
                        st.markdown(f'<p class="project-description">{escape(v.description or "Project description can be added later.")}</p>',
                                    unsafe_allow_html=True)
                        chips(chip(modes.NAMES[v.lead_mode], "ok"))
                        members = ", ".join(m.name for m in v.members)
                        count = len(v.members)
                        st.markdown(f'<div class="project-team"><strong>Team:</strong> {escape(members)}'
                                    f'<span>{count} {"member" if count == 1 else "members"}</span></div>', unsafe_allow_html=True)
                        _, open_col = st.columns([3, 1])
                        open_col.button("Open", key=f"open_{v.id}", icon=":material/arrow_forward:", type="primary",
                                        width="stretch", on_click=state.open_venture, args=(v.id,))
            with st.expander("Join a project", icon=":material/group_add:"):
                _join_form(account)
    if state.dialog() == "create_project":
        _project_dialog(account)
    elif state.dialog().startswith("delete_project:"):
        _delete_project_dialog(account, state.dialog().split(":", 1)[1])


def _open_delete(venture_id: str) -> None:
    st.session_state[f"project_options_{venture_id}"] = False
    state.open_dialog(f"delete_project:{venture_id}")


@st.dialog("Delete project", width="medium", on_dismiss=state.close_dialog)
def _delete_project_dialog(account: access.Account, venture_id: str) -> None:
    if state.cloud_storage():
        st.info("Cloud project deletion is not available in this demo.")
        return
    try:
        v = state.repo().get(venture_id)
    except KeyError:
        state.close_dialog()
        st.rerun()
    if not access.is_owner(account, v):
        st.error("Only the project owner can delete this project.")
        return
    with st.container(key="delete_project_confirmation"):
        st.write(f"Permanently delete **{md(v.name)}**?")
        st.warning("This deletes the project, conversations, plans, practice records and uploaded files for all "
                   "members. It cannot be undone.")
        confirmation = st.text_input("Type the project name to confirm", key=f"delete_name_{venture_id}")
        cancel, delete = st.columns(2)
        if cancel.button("Cancel", width="stretch"):
            state.close_dialog()
            st.rerun()
        if delete.button("Delete permanently", type="primary", disabled=confirmation != v.name,
                         key=f"confirm_delete_{venture_id}", width="stretch"):
            try:
                teams.delete_workspace(state.repo(), state.filestore(), account, venture_id, confirmation)
            except (PermissionError, ValueError, OSError, KeyError):
                st.error("Deletion could not finish. Refresh the project list and try again. "
                         "If cleanup partially completed, some uploaded files may already be removed.")
                return
            state.close_dialog()
            state.flash("success", "Project deleted.", "projects")
            st.rerun()


@st.dialog("New Project", width="large", on_dismiss=state.close_dialog)
def _project_dialog(account: access.Account) -> None:
    # Creation changes the route; a full rerun closes the dialog and opens the workspace.
    if state.app_state().venture_id:
        st.rerun()
    prefix = f"create_project_{account.id}"
    second = bool(st.session_state.get(f"{prefix}_pending"))
    st.markdown(
        '<div class="project-steps" aria-label="Creation progress">'
        f'<span class="project-step {"done" if second else "current"}"'
        f' aria-current="{"false" if second else "step"}"><b>1</b> Project details</span>'
        '<span class="project-step-line"></span>'
        f'<span class="project-step {"current" if second else ""}"'
        f' aria-current="{"step" if second else "false"}"><b>2</b> Virtual EIR</span></div>',
        unsafe_allow_html=True)
    if st.session_state.get(f"{prefix}_pending"):
        _choose_mentor(account, prefix)
    else:
        _create_form(account, prefix)


# ---- create, step 1: the basics and two questions ----
def _create_form(account: access.Account, prefix: str) -> None:
    st.caption("Tell us about your venture.")
    with st.form(prefix, border=False):
        st.text_input("Project name", key=f"{prefix}_name")
        st.text_input("One-line description", placeholder="Who do you help, and with what?",
                      key=f"{prefix}_description")
        st.radio("Has anyone outside your team signed up, tried it or paid?", list(Traction), index=1,
                 format_func=lambda t: t.value, horizontal=True, key=f"{prefix}_traction")
        st.radio("What do you need first?", list(Goal), format_func=lambda g: g.value, horizontal=True,
                 key=f"{prefix}_goal")
        with st.expander("Optional context"):
            a, b = st.columns(2)
            a.selectbox("Current situation (approximate)", list(Stage), format_func=lambda s: s.value,
                        key=f"{prefix}_stage")
            b.selectbox("Project type", list(VentureType), format_func=lambda t: t.value, key=f"{prefix}_type")
            st.caption("Background labels, not a required sequence or a progress score.")
            st.selectbox("Your background", BACKGROUNDS, index=len(BACKGROUNDS) - 1, key=f"{prefix}_background")
            st.checkbox("Involves university-owned or other sensitive IP", key=f"{prefix}_ip")
        _, next_col = st.columns([1, 1])
        with next_col:
            st.form_submit_button("Next: choose your Virtual EIR", type="primary", key=f"{prefix}_submit",
                                  width="stretch", on_click=_prepare, args=(prefix,))
    if error := st.session_state.get(f"{prefix}_error"):
        st.error(error)


def _prepare(prefix: str) -> None:
    """Keep the answers (form values) for step 2."""
    values = st.session_state
    if not values[f"{prefix}_name"].strip():
        values[f"{prefix}_error"] = "Enter a project name."
        return
    values.pop(f"{prefix}_error", None)
    values.pop(f"{prefix}_draft", None)
    fields = ("name", "description", "traction", "goal", "stage", "type", "background", "ip")
    values[f"{prefix}_pending"] = {f: values[f"{prefix}_{f}"] for f in fields}


# ---- create, step 2: the recommendation, and the team's choice ----
def _choose_mentor(account: access.Account, prefix: str) -> None:
    p = st.session_state[f"{prefix}_pending"]
    recommended = modes.recommend(p["traction"], p["goal"], p["type"])
    with st.container(border=False, key="choose_mentor"):
        st.markdown("#### Choose your Virtual EIR")
        st.markdown(f"We recommend **{modes.SHORT_NAMES[recommended]}** based on your venture’s current stage and goals.")
        for col, mode in zip(st.columns(2), LeadMode):
            with col, st.container(border=True):
                st.markdown(f"**{modes.NAMES[mode]}**" + (" · recommended" if mode == recommended else ""))
                st.caption(modes.DESCRIPTIONS[mode])
                st.button(f"Start with {modes.SHORT_NAMES[mode]}", key=f"{prefix}_start_{mode.value}",
                          type="primary" if mode == recommended else "secondary", width="stretch",
                          on_click=_create_workspace, args=(account, prefix, mode))
        st.caption("Your Virtual EIR is an AI advisor that complements AIN’s human EIRs. "
                   "You can switch later and keep your venture’s records.")
        st.button("Back", key=f"{prefix}_back", icon=":material/arrow_back:", on_click=_back_to_form,
                  args=(prefix,))
        if error := st.session_state.get(f"{prefix}_error"):
            st.error(error)


def _back_to_form(prefix: str) -> None:
    """Restore widget values cleaned up while the first-step form was hidden."""
    pending = st.session_state[f"{prefix}_pending"]
    for field, value in pending.items():
        st.session_state[f"{prefix}_{field}"] = value
    st.session_state.pop(f"{prefix}_pending")


def _create_workspace(account: access.Account, prefix: str, mode: LeadMode) -> None:
    """Commit before the next app render chooses its route."""
    p = st.session_state[f"{prefix}_pending"]
    v = st.session_state.get(f"{prefix}_draft")
    if v is not None and v.lead_mode != mode:
        st.session_state[f"{prefix}_error"] = "Retry with your chosen Virtual EIR, or go Back to start a new request."
        return
    if v is None:
        # Build once locally, retaining the same ID if an HTTP response is lost after the server committed.
        v = teams.create_workspace(InMemoryRepository([]), account, p["name"], p["description"],
                                   background=p["background"], stage=p["stage"], venture_type=p["type"],
                                   ip_sensitive=p["ip"], lead_mode=mode, traction=p["traction"], goal=p["goal"])
        st.session_state[f"{prefix}_draft"] = v
    try:
        target = state.repo()
        try:
            confirmed = target.get(v.id)
        except KeyError:
            target.save(v)
        else:
            if not confirmed.member_for_account(account.id):
                raise CloudStorageError("The project could not be confirmed. Your form has been kept.")
            v = confirmed
    except CloudStorageError as err:
        st.session_state[f"{prefix}_error"] = str(err) + " Your form is kept; retry when the connection is ready."
        return
    for suffix in ("pending", "draft", "error"):
        st.session_state.pop(f"{prefix}_{suffix}", None)
    state.open_venture(v.id)


# ---- join ----
def _join_form(account: access.Account) -> None:
    code = st.text_input("Invitation code", placeholder="AIN-…", key=f"join_code_{account.id}")
    if not code.strip():
        st.caption("Ask the project owner for the demo code shown under Members in the project menu.")
        return
    v = teams.find_invited_venture(state.repo(), code)
    if v is None:
        st.warning("No project matches this invitation code.")
        return
    with st.container(border=True):
        st.markdown(f"#### {escape(v.name)}")
        st.write(f"Invitation preview · {len(v.members)} current members · {modes.NAMES[v.lead_mode]}")
        if v.member_for_account(account.id):
            st.info("You are already a member of this project.")
            st.button("Open the joined project", key=f"open_joined_{v.id}_{account.id}",
                      on_click=state.open_venture, args=(v.id,))
            return
        st.write(f"Join as **{account.name}** (`{account.id}`). Members share the Virtual EIR chat, the Overview and the "
                 "Action Plan.")
        st.selectbox("Your background for this project", BACKGROUNDS, index=len(BACKGROUNDS) - 1,
                     key=f"join_background_{account.id}")
        st.button("Join project", type="primary", key=f"join_submit_{account.id}",
                  on_click=_accept_invitation, args=(account,))
        if error := st.session_state.get(f"join_error_{account.id}"):
            st.error(error)


def _accept_invitation(account: access.Account) -> None:
    """Join before rerender, avoiding a transient mixture of lobby and workspace."""
    try:
        v = teams.find_invited_venture(state.repo(), st.session_state.get(f"join_code_{account.id}", ""))
        if v is None:
            st.session_state[f"join_error_{account.id}"] = "This invitation is no longer available."
            return
        teams.join_venture(v, account, st.session_state.get(f"join_background_{account.id}", "Other"))
        state.repo().save(v)
    except CloudStorageError as err:
        st.session_state[f"join_error_{account.id}"] = str(err) + " Please retry; your invitation code is kept."
        # Do not expose a full venture snapshot before membership is successfully saved.
        return
    st.session_state.pop(f"join_error_{account.id}", None)
    state.open_venture(v.id)