"""Welcome onboarding screen (F8) - skippable."""
import pandas as pd
import streamlit as st
from src.db import get_session
from src.profile_service import set_description, add_rating


@st.cache_data
def get_onboarding_catalog():
    """Load items grouped by domain, sorted by popularity for easy selection."""
    df = pd.read_csv("data/items.csv")
    df_sorted = df.sort_values(by="popularity", ascending=False)
    catalogs = {}
    for d in ["game", "movie", "music"]:
        sub = df_sorted[df_sorted["domain"] == d]
        items = {}
        for _, row in sub.iterrows():
            y = f" ({int(row.year)})" if pd.notna(row.year) and row.year > 0 else ""
            c = f" · {row.creator}" if pd.notna(row.creator) and str(row.creator).strip() else ""
            label = f"{row.title}{y}{c}"
            items[label] = int(row.item_id)
        catalogs[d] = items
    return catalogs


user_id = st.session_state["user_id"]
username = st.session_state.get("username", "there")

st.title(f"Welcome, {username}")
st.write("Personalize your recommendations by describing your taste or picking titles you enjoy, or skip for now.")

if st.button("Skip for now", use_container_width=True):
    st.session_state["show_welcome"] = False
    st.rerun()

st.divider()

st.subheader("1. Describe your taste")
desc = st.text_area(
    "What kind of atmosphere, moods, or genres do you love?",
    placeholder="e.g. I love dark atmospheric sci-fi games, Christopher Nolan films, and melancholic indie tracks...",
    max_chars=500,
)

st.divider()

st.subheader("2. Pick titles you enjoy")
st.caption("Select at least 3 titles per category to jumpstart your recommendations. They will be added to your library with 5 stars.")

catalog = get_onboarding_catalog()

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("**Games**")
    selected_games = st.multiselect(
        "Games you enjoy",
        options=list(catalog["game"].keys()),
        placeholder="Choose games...",
        label_visibility="collapsed",
        key="ob_games",
    )
with col2:
    st.markdown("**Movies**")
    selected_movies = st.multiselect(
        "Movies you enjoy",
        options=list(catalog["movie"].keys()),
        placeholder="Choose movies...",
        label_visibility="collapsed",
        key="ob_movies",
    )
with col3:
    st.markdown("**Music**")
    selected_music = st.multiselect(
        "Tracks you enjoy",
        options=list(catalog["music"].keys()),
        placeholder="Choose tracks...",
        label_visibility="collapsed",
        key="ob_music",
    )

st.markdown("<br>", unsafe_allow_html=True)

if st.button("Save & Start Exploring", type="primary", use_container_width=True):
    with get_session() as sess:
        if desc.strip():
            set_description(sess, user_id, desc.strip())

        for label in selected_games:
            item_id = catalog["game"][label]
            add_rating(sess, user_id, item_id, 5)

        for label in selected_movies:
            item_id = catalog["movie"][label]
            add_rating(sess, user_id, item_id, 5)

        for label in selected_music:
            item_id = catalog["music"][label]
            add_rating(sess, user_id, item_id, 5)

    st.session_state["show_welcome"] = False
    st.rerun()
