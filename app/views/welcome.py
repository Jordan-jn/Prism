"""Welcome onboarding screen (F8) with 3-domain favorite item picker and review slider."""
import pandas as pd
import streamlit as st
from src.db import get_session
from src.profile_service import set_description, add_rating


def prev_slide(cat: str):
    key = f"ob_idx_{cat}"
    st.session_state[key] = max(0, st.session_state.get(key, 0) - 1)


def next_slide(cat: str, max_idx: int):
    key = f"ob_idx_{cat}"
    st.session_state[key] = min(max_idx, st.session_state.get(key, 0) + 1)


def remove_chosen(ms_key: str, label: str, cat: str):
    current = st.session_state.get(ms_key, [])
    if label in current:
        current.remove(label)
        st.session_state[ms_key] = current
        key = f"ob_idx_{cat}"
        st.session_state[key] = max(0, st.session_state.get(key, 0) - 1)


@st.cache_data
def get_onboarding_data():
    """Load items grouped by domain, sorted by popularity for easy selection."""
    df = pd.read_csv("data/items.csv")
    df_sorted = df.sort_values(by="popularity", ascending=False)
    
    domain_labels = {"game": {}, "movie": {}, "music": {}}
    items_by_id = {}

    for _, row in df_sorted.iterrows():
        iid = int(row["item_id"])
        dom = row["domain"]
        y = f" ({int(row.year)})" if pd.notna(row.year) and row.year > 0 else ""
        c = f" · {row.creator}" if pd.notna(row.creator) and str(row.creator).strip() else ""
        label = f"{row.title}{y}{c}"
        
        domain_labels[dom][label] = iid
        items_by_id[iid] = {
            "id": iid,
            "domain": dom,
            "title": row.title,
            "creator": str(row.creator) if pd.notna(row.creator) else "",
            "year": int(row.year) if pd.notna(row.year) and row.year > 0 else None,
            "tags": [t for t in str(row.tags).split() if t] if pd.notna(row.tags) else [],
            "description": str(row.description) if pd.notna(row.description) else "",
        }

    return domain_labels, items_by_id


user_id = st.session_state["user_id"]
username = st.session_state.get("username", "there")

domain_labels, items_by_id = get_onboarding_data()

st.title(f"Welcome, {username}")
st.write("Personalize your recommendations by describing your taste or picking titles you enjoy, or skip for now.")

if st.button("Skip for now", use_container_width=True):
    st.session_state["show_welcome"] = False
    st.rerun()

st.divider()

# ── 1. Describe your taste ──
st.subheader("1. Describe your taste")
desc = st.text_area(
    "What kind of atmosphere, moods, or genres do you love?",
    placeholder="e.g. I love dark atmospheric sci-fi games, Christopher Nolan films, and melancholic indie tracks...",
    max_chars=500,
)

st.divider()

# ── 2. Pick titles you enjoy ──
st.subheader("2. Pick titles you enjoy")
st.caption("Select at least 3 titles per category to jumpstart your recommendations. They will be added to your library with 5 stars.")

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("**Games**")
    selected_games = st.multiselect(
        "Games you enjoy",
        options=list(domain_labels["game"].keys()),
        placeholder="Choose games...",
        label_visibility="collapsed",
        key="ob_games",
    )
with col2:
    st.markdown("**Movies**")
    selected_movies = st.multiselect(
        "Movies you enjoy",
        options=list(domain_labels["movie"].keys()),
        placeholder="Choose movies...",
        label_visibility="collapsed",
        key="ob_movies",
    )
with col3:
    st.markdown("**Music**")
    selected_music = st.multiselect(
        "Tracks you enjoy",
        options=list(domain_labels["music"].keys()),
        placeholder="Choose tracks...",
        label_visibility="collapsed",
        key="ob_music",
    )

# ── 3. Review your choices (Option A: Category Slider Tabs) ──
total_chosen = len(selected_games) + len(selected_movies) + len(selected_music)
if total_chosen > 0:
    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("3. Review your choices")
    st.caption("Slide through your chosen titles. If you selected something by mistake, remove it below.")

    tab_g, tab_m, tab_mu = st.tabs([
        f"Games ({len(selected_games)})",
        f"Movies ({len(selected_movies)})",
        f"Music ({len(selected_music)})",
    ])

    categories = [
        ("game", "ob_games", selected_games, tab_g),
        ("movie", "ob_movies", selected_movies, tab_m),
        ("music", "ob_music", selected_music, tab_mu),
    ]

    for cat_code, ms_key, items_list, tab in categories:
        with tab:
            if not items_list:
                st.caption(f"No {cat_code}s chosen yet. Pick titles above.")
            else:
                total_cat = len(items_list)
                c_idx = max(0, min(st.session_state.get(f"ob_idx_{cat_code}", 0), total_cat - 1))
                st.session_state[f"ob_idx_{cat_code}"] = c_idx

                n_prev, n_count, n_next = st.columns([1, 2, 1])
                with n_prev:
                    st.button(
                        "←",
                        key=f"ob_prev_{cat_code}",
                        disabled=(c_idx == 0),
                        use_container_width=True,
                        on_click=prev_slide,
                        args=(cat_code,),
                    )
                with n_count:
                    st.markdown(
                        f"<div style='text-align:center; padding-top:6px; font-size:0.85rem; font-weight:500; color:#9CA3AF;'>"
                        f"{c_idx + 1} of {total_cat}</div>",
                        unsafe_allow_html=True,
                    )
                with n_next:
                    st.button(
                        "→",
                        key=f"ob_next_{cat_code}",
                        disabled=(c_idx >= total_cat - 1),
                        use_container_width=True,
                        on_click=next_slide,
                        args=(cat_code, total_cat - 1),
                    )

                active_label = items_list[c_idx]
                active_id = domain_labels[cat_code][active_label]
                active_item = items_by_id[active_id]

                with st.container(border=True):
                    yr = f" · {active_item['year']}" if active_item["year"] else ""
                    cr = f" · {active_item['creator']}" if active_item["creator"] else ""

                    st.markdown(f"### {active_item['title']}")
                    st.caption(f"{cat_code.capitalize()}{yr}{cr}")

                    if active_item["tags"]:
                        t_html = " ".join([f"<code>{t}</code>" for t in active_item["tags"][:5]])
                        st.markdown(t_html, unsafe_allow_html=True)

                    if active_item["description"]:
                        desc_txt = active_item["description"][:160]
                        if len(active_item["description"]) > 160:
                            desc_txt += "…"
                        st.caption(desc_txt)

                    st.button(
                        "✕ Remove from choices",
                        key=f"ob_rm_{cat_code}_{active_id}",
                        type="secondary",
                        use_container_width=True,
                        on_click=remove_chosen,
                        args=(ms_key, active_label, cat_code),
                    )

st.markdown("<br>", unsafe_allow_html=True)

# ── Save Button ──
if st.button("Save & Start Exploring", type="primary", use_container_width=True):
    with get_session() as sess:
        if desc.strip():
            set_description(sess, user_id, desc.strip())

        for label in selected_games:
            item_id = domain_labels["game"][label]
            add_rating(sess, user_id, item_id, 5)

        for label in selected_movies:
            item_id = domain_labels["movie"][label]
            add_rating(sess, user_id, item_id, 5)

        for label in selected_music:
            item_id = domain_labels["music"][label]
            add_rating(sess, user_id, item_id, 5)

    st.session_state["show_welcome"] = False
    st.rerun()
