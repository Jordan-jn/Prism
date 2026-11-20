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
current_dark = st.session_state.get("dark_mode", False)
is_dark = st.toggle(
    "Dark Mode",
    value=current_dark,
    key="settings_dark_mode_toggle",
)
if is_dark != current_dark:
    st.session_state["dark_mode"] = is_dark
    st.query_params["dark"] = "1" if is_dark else "0"
    st.rerun()

st.divider()

# 2. Profile Visibility
st.markdown("#### Profile Visibility")
with get_session() as sess:
    user = sess.query(User).filter(User.id == user_id).first()
    is_public = user.is_public if user else True

new_visibility = st.checkbox(
    "Public profile (allows discovery in similar taste matching)",
    value=is_public,
)

if new_visibility != is_public:
    with get_session() as sess:
        u = sess.query(User).filter(User.id == user_id).first()
        if u:
            u.is_public = new_visibility
            sess.commit()
            st.session_state["is_public"] = new_visibility
            st.toast("Privacy preference saved", icon="✅")
            st.rerun()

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
