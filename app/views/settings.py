"""Settings View: profile visibility, logout, and account deletion."""
import streamlit as st
from src.auth import delete_account
from src.db import get_session
from src.models import User

user_id = st.session_state["user_id"]
username = st.session_state.get("username", "")

st.title("Account Settings")

# 1. Appearance
st.markdown("#### Appearance")

if "settings_dark_mode_toggle" not in st.session_state:
    st.session_state["settings_dark_mode_toggle"] = st.session_state.get("dark_mode", False)


def on_dark_mode_toggle():
    val = st.session_state.get("settings_dark_mode_toggle", False)
    st.session_state["dark_mode"] = val


st.toggle(
    "Dark Mode",
    key="settings_dark_mode_toggle",
    on_change=on_dark_mode_toggle,
)

st.divider()

# 2. Profile Visibility
st.markdown("#### Profile Visibility")

if "settings_public_profile_checkbox" not in st.session_state:
    with get_session() as sess:
        user = sess.query(User).filter(User.id == user_id).first()
        st.session_state["settings_public_profile_checkbox"] = user.is_public if user else True
    st.session_state["is_public"] = st.session_state["settings_public_profile_checkbox"]


def on_visibility_toggle():
    new_val = st.session_state.get("settings_public_profile_checkbox", True)
    with get_session() as sess:
        u = sess.query(User).filter(User.id == user_id).first()
        if u:
            u.is_public = new_val
            sess.commit()
    st.session_state["is_public"] = new_val
    st.toast("Privacy preference saved", icon=":material/check:")


st.checkbox(
    "Public profile (allows discovery in similar taste matching)",
    key="settings_public_profile_checkbox",
    on_change=on_visibility_toggle,
)

st.divider()

# 2. Log Out
st.markdown("#### Session")
if st.button("Sign Out", type="secondary"):
    st.session_state.clear()
    st.query_params.clear()
    st.rerun()

st.divider()

# 3. Danger Zone: Delete Account
st.markdown("#### Delete Account")
st.caption("Permanently removes your account, personal taste description, catalog ratings, and feedback history.")

confirm_name = st.text_input(f"Type your username '{username}' to confirm:")

if st.button("Delete Account", type="primary"):
    if confirm_name.strip() == username:
        with get_session() as sess:
            delete_account(sess, user_id)
        st.session_state.clear()
        st.query_params.clear()
        st.success("Your account has been deleted.")
        st.rerun()
    else:
        st.error("Username confirmation does not match.")
