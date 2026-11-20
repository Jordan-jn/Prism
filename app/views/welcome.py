"""Welcome onboarding screen (F8) - skippable."""
import streamlit as st
from src.db import get_session
from src.profile_service import set_description, add_rating, search_items

user_id = st.session_state["user_id"]
st.title(f"👋 Welcome to the App, {st.session_state.get('username')}!")
st.write("Let's personalize your taste profile. You can complete this or skip anytime.")

if st.button("⏩ Skip for now", use_container_width=True):
    st.session_state["show_welcome"] = False
    st.rerun()

st.divider()

st.subheader("1. Describe your taste")
desc = st.text_area(
    "What kind of atmosphere, moods, or genres do you love?",
    placeholder="e.g. I love dark atmospheric sci-fi games and melancholic acoustic indie tracks...",
    max_chars=500,
)

if st.button("Save Description & Continue"):
    if desc.strip():
        with get_session() as sess:
            clean_desc, tags, source = set_description(sess, user_id, desc)
            st.session_state["show_welcome"] = False
            st.success(f"Extracted {len(tags)} tags ({source}): {', '.join(tags)}")
            st.rerun()
    else:
        st.session_state["show_welcome"] = False
        st.rerun()
