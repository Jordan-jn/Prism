"""Login and Sign-Up view."""
import streamlit as st
from src.auth import authenticate, register_user
from src.db import get_session

st.title("PRISM · Sign In")
st.caption("A multi-domain recommendation system connecting Games, Movies, and Music through a unified 48-tag semantic vocabulary.")

tab_login, tab_signup = st.tabs(["Sign In", "Create Account"])

with tab_login:
    with st.form("login_form"):
        username = st.text_input("Username", key="login_username").strip()
        password = st.text_input("Password", type="password", key="login_password")
        submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)

        if submitted:
            if not username or not password:
                st.error("Please enter both username and password.")
            else:
                try:
                    with get_session() as sess:
                        user = authenticate(sess, username, password)
                        st.session_state["user_id"] = user.id
                        st.session_state["username"] = user.username
                        st.session_state["is_public"] = user.is_public
                        st.query_params["u"] = user.username
                        st.rerun()
                except ValueError as e:
                    st.error(str(e))

with tab_signup:
    with st.form("signup_form"):
        new_username = st.text_input("Username (3-30 characters)", key="reg_username").strip()
        new_password = st.text_input("Password (min 8 characters)", type="password", key="reg_password")
        email = st.text_input("Email (optional)", key="reg_email").strip()
        registered = st.form_submit_button("Create Account", type="primary", use_container_width=True)

        if registered:
            try:
                with get_session() as sess:
                    user = register_user(sess, new_username, new_password, email=email or None)
                    st.session_state["user_id"] = user.id
                    st.session_state["username"] = user.username
                    st.session_state["is_public"] = True
                    st.session_state["show_welcome"] = True
                    st.query_params["u"] = user.username
                    st.rerun()
            except ValueError as e:
                st.error(str(e))
