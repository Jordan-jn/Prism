"""Login and Sign-Up view."""
import streamlit as st
from src.auth import authenticate, register_user, sign_session_token
from src.config import MAX_PASSWORD_CHARS
from src.db import get_session

st.title("PRISM · Sign In")
st.caption("Connect games, movies, and music in one cross-domain taste profile.")

tab_login, tab_signup = st.tabs(["Sign In", "Create Account"])

with tab_login:
    with st.form("login_form"):
        username = st.text_input("Username", key="login_username", max_chars=30).strip()
        password = st.text_input("Password", type="password", key="login_password", max_chars=MAX_PASSWORD_CHARS)
        submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)

        if submitted:
            if not username or not password:
                st.error("Please enter both username and password.")
            else:
                try:
                    with get_session() as sess:
                        user = authenticate(sess, username, password)
                        token = sign_session_token(user.username)
                        st.session_state["user_id"] = user.id
                        st.session_state["username"] = user.username
                        st.session_state["is_public"] = user.is_public
                        st.session_state["session_token"] = token
                        st.query_params["s"] = token
                        st.rerun()
                except ValueError as e:
                    st.error(str(e))

with tab_signup:
    with st.form("signup_form"):
        new_username = st.text_input("Username (3-30 characters)", key="reg_username", max_chars=30).strip()
        new_password = st.text_input("Password (8-128 characters)", type="password", key="reg_password", max_chars=MAX_PASSWORD_CHARS)
        email = st.text_input("Email (optional)", key="reg_email", max_chars=100).strip()
        registered = st.form_submit_button("Create Account", type="primary", use_container_width=True)

        if registered:
            try:
                with get_session() as sess:
                    user = register_user(sess, new_username, new_password, email=email or None)
                    token = sign_session_token(user.username)
                    st.session_state["user_id"] = user.id
                    st.session_state["username"] = user.username
                    st.session_state["is_public"] = True
                    st.session_state["show_welcome"] = True
                    st.session_state["session_token"] = token
                    st.query_params["s"] = token
                    st.rerun()
            except ValueError as e:
                st.error(str(e))
