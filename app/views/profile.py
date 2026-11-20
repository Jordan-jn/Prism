"""Profile & Library View — Clean, modern, unslopified interface."""
import random
from urllib.parse import quote_plus
import streamlit as st
from src.db import get_session
from src.models import Profile
from src.profile_service import (
    add_custom_item,
    add_rating,
    get_item_tag_names,
    get_user_tags,
    list_ratings,
    remove_rating,
    search_items,
    set_description,
    set_user_tags,
)
from src.tags import GENRE_TAGS, MOOD_TAGS, MUSIC_TAGS, THEME_TAGS, VOCAB


def external_url(domain: str, title: str, creator: str = "") -> tuple[str, str, str]:
    """Return (site_name, emoji, url) for external media search."""
    q = quote_plus(f"{title} {creator}".strip())
    if domain == "game":
        return "Steam", "🎮", f"https://store.steampowered.com/search/?term={q}"
    elif domain == "movie":
        return "IMDb", "🎬", f"https://www.imdb.com/find/?q={q}"
    else:
        return "Spotify", "🎵", f"https://open.spotify.com/search/{quote_plus(title)}"


user_id = st.session_state["user_id"]
username = st.session_state.get("username", "User")
dark = st.session_state.get("dark_mode", False)

# ── Design tokens ────────────────────────────────────────────────────────────
BORDER = "#1E293B" if dark else "#E2E8F0"
TEXT_MUTED = "#94A3B8" if dark else "#64748B"
TEXT_MAIN = "#F8FAFC" if dark else "#0F172A"

# ── Load data ────────────────────────────────────────────────────────────────
with get_session() as sess:
    profile = sess.query(Profile).filter(Profile.user_id == user_id).first()
    current_desc = profile.description if profile else ""
    current_tags = set(get_user_tags(sess, user_id))
    rated_games = [
        ({"id": i.id, "title": i.title, "creator": i.creator, "year": i.year}, s)
        for i, s in list_ratings(sess, user_id, domain="game")
    ]
    rated_movies = [
        ({"id": i.id, "title": i.title, "creator": i.creator, "year": i.year}, s)
        for i, s in list_ratings(sess, user_id, domain="movie")
    ]
    rated_music = [
        ({"id": i.id, "title": i.title, "creator": i.creator, "year": i.year}, s)
        for i, s in list_ratings(sess, user_id, domain="music")
    ]

total_rated = len(rated_games) + len(rated_movies) + len(rated_music)

# ── Header ───────────────────────────────────────────────────────────────────
st.title("Profile & Library")
st.caption("Manage your taste preferences, semantic tags, and rated collection across domains.")

# ── Taste Preferences Card ───────────────────────────────────────────────────
with st.container(border=True):
    col_desc, col_tags = st.columns([1, 1], gap="large")

    with col_desc:
        st.markdown("**Taste Description**")
        st.caption("Describe your favorite themes, atmospheres, or narrative vibes (max 500 chars).")

        desc_input = st.text_area(
            "Description",
            value=current_desc,
            max_chars=500,
            height=110,
            label_visibility="collapsed",
            placeholder="e.g. Atmospheric sci-fi with deep narrative mystery, paired with melancholic acoustic and synth soundscapes...",
        )

        c_btn, c_char = st.columns([1, 1])
        with c_btn:
            if st.button("Extract Tags", type="primary", use_container_width=True):
                with get_session() as sess:
                    _, tags, source = set_description(sess, user_id, desc_input)
                st.toast(f"Extracted {len(tags)} tags via {source}", icon="✅")
                st.rerun()
        with c_char:
            st.markdown(
                f"<div style='text-align:right; padding-top:8px; font-size:0.75rem; color:{TEXT_MUTED};'>"
                f"{len(desc_input)} / 500 characters</div>",
                unsafe_allow_html=True,
            )

    with col_tags:
        st.markdown(f"**Active Semantic Tags** ({len(current_tags)})")
        st.caption("Shared vocabulary tags used to compute your cross-domain matches.")

        if current_tags:
            tags_html = " ".join([f"<code>{t}</code>" for t in sorted(current_tags)])
            st.markdown(f"<div style='margin-bottom:12px;'>{tags_html}</div>", unsafe_allow_html=True)
        else:
            st.caption("No tags yet. Write a description or pick tags manually below.")

        with st.expander("Fine-tune tags manually", expanded=False):
            t1, t2, t3, t4 = st.tabs(["Genres", "Themes", "Moods", "Music"])
            with t1:
                sel_g = st.multiselect("Genres", GENRE_TAGS, default=[t for t in GENRE_TAGS if t in current_tags], label_visibility="collapsed", key="sel_g")
            with t2:
                sel_t = st.multiselect("Themes", THEME_TAGS, default=[t for t in THEME_TAGS if t in current_tags], label_visibility="collapsed", key="sel_t")
            with t3:
                sel_m = st.multiselect("Moods", MOOD_TAGS, default=[t for t in MOOD_TAGS if t in current_tags], label_visibility="collapsed", key="sel_m")
            with t4:
                sel_mu = st.multiselect("Music", MUSIC_TAGS, default=[t for t in MUSIC_TAGS if t in current_tags], label_visibility="collapsed", key="sel_mu")

            if st.button("Save Manual Tags", use_container_width=True):
                all_sel = list(set(sel_g + sel_t + sel_m + sel_mu))
                with get_session() as sess:
                    set_user_tags(sess, user_id, all_sel, source="user")
                st.toast("Tags updated successfully!", icon="✅")
                st.rerun()

st.markdown("---")

# ── Library by Domain ────────────────────────────────────────────────────────
tab_games, tab_movies, tab_music = st.tabs([
    f"🎮 Games ({len(rated_games)})",
    f"🎬 Movies ({len(rated_movies)})",
    f"🎵 Music ({len(rated_music)})",
])

domains_config = [
    ("game", tab_games, "Game", "Developer", rated_games),
    ("movie", tab_movies, "Movie", "Director", rated_movies),
    ("music", tab_music, "Track", "Artist", rated_music),
]

for dom_code, dom_tab, dom_singular, dom_creator_label, dom_rated in domains_config:
    dom_plural = f"{dom_singular}s"

    with dom_tab:
        col_rated, col_explore = st.columns([1, 1], gap="large")

        # ── LEFT: Rated Items ──
        with col_rated:
            st.markdown(f"#### My Rated {dom_plural}")
            if not dom_rated:
                st.markdown(
                    f"<div style='padding:32px 16px; text-align:center; color:{TEXT_MUTED}; "
                    f"border:1px dashed {BORDER}; border-radius:10px; font-size:0.875rem;'>"
                    f"No {dom_plural.lower()} rated yet.<br>Rate titles from the catalog on the right.</div>",
                    unsafe_allow_html=True,
                )
            else:
                for item_dict, score in dom_rated:
                    with st.container(border=True):
                        c_info, c_stars, c_link, c_del = st.columns([5, 2, 1, 1])
                        with c_info:
                            yr = f" · {item_dict['year']}" if item_dict["year"] else ""
                            cr = f" · {item_dict['creator']}" if item_dict["creator"] else ""
                            st.markdown(f"**{item_dict['title']}**")
                            st.caption(f"{dom_singular}{yr}{cr}")
                        with c_stars:
                            star_str = "★" * score + "☆" * (5 - score)
                            st.markdown(
                                f"<div style='padding-top:4px; font-size:0.9rem; color:#F59E0B; "
                                f"font-weight:600;'>{star_str}</div>",
                                unsafe_allow_html=True,
                            )
                        with c_link:
                            site_name, site_icon, site_url = external_url(
                                dom_code, item_dict["title"], item_dict.get("creator", "")
                            )
                            st.link_button(
                                site_icon,
                                site_url,
                                use_container_width=True,
                                help=f"Search on {site_name}",
                            )
                        with c_del:
                            if st.button("✕", key=f"del_{item_dict['id']}", help="Remove rating"):
                                with get_session() as sess:
                                    remove_rating(sess, user_id, item_dict["id"])
                                st.rerun()

        # ── RIGHT: Explore Catalog ──
        with col_explore:
            st.markdown(f"#### Explore {dom_plural}")

            c_q, c_v = st.columns([3, 2])
            with c_q:
                q_text = st.text_input(
                    "Search title or creator",
                    key=f"search_{dom_code}",
                    placeholder=f"Search {dom_plural.lower()}...",
                    label_visibility="collapsed",
                )
            with c_v:
                vibe_filter = st.selectbox(
                    "Filter Vibe",
                    key=f"vibe_{dom_code}",
                    options=["All Vibes", "action", "sci-fi", "atmospheric", "dark", "cozy", "emotional", "energetic", "story-rich", "relaxing", "horror"],
                    label_visibility="collapsed",
                )

            sel_vibe = None if vibe_filter == "All Vibes" else vibe_filter

            with get_session() as sess:
                raw_items = search_items(sess, query=q_text, domain=dom_code, tag=sel_vibe, limit=300)
                catalog_results = [
                    {
                        "id": r.id,
                        "title": r.title,
                        "creator": r.creator,
                        "year": r.year,
                        "description": r.description,
                        "tags": get_item_tag_names(sess, r.id),
                    }
                    for r in raw_items
                ]

            if not catalog_results:
                st.caption(f"No {dom_plural.lower()} matched your search.")
            else:
                total_cat = len(catalog_results)

                c_top1, c_top2 = st.columns([2, 1])
                with c_top1:
                    st.caption(f"{total_cat} titles available")
                with c_top2:
                    view_pref = st.radio(
                        "View",
                        ["Card", "List"],
                        horizontal=True,
                        key=f"view_{dom_code}",
                        label_visibility="collapsed",
                    )

                if view_pref == "Card":
                    slide_key = f"slide_{dom_code}"
                    if slide_key not in st.session_state:
                        st.session_state[slide_key] = 0

                    c_idx = max(0, min(st.session_state[slide_key], total_cat - 1))
                    st.session_state[slide_key] = c_idx

                    # Navigation toolbar
                    n_prev, n_count, n_next, n_rand = st.columns([1, 2, 1, 1])
                    with n_prev:
                        if st.button("←", key=f"prev_{dom_code}", disabled=(c_idx == 0), use_container_width=True):
                            st.session_state[slide_key] -= 1
                            st.rerun()
                    with n_count:
                        st.markdown(
                            f"<div style='text-align:center; padding-top:6px; font-size:0.8rem; color:{TEXT_MUTED};'>"
                            f"{c_idx + 1} of {total_cat}</div>",
                            unsafe_allow_html=True,
                        )
                    with n_next:
                        if st.button("→", key=f"next_{dom_code}", disabled=(c_idx >= total_cat - 1), use_container_width=True):
                            st.session_state[slide_key] += 1
                            st.rerun()
                    with n_rand:
                        if st.button("⟳", key=f"rand_{dom_code}", help="Shuffle", use_container_width=True):
                            st.session_state[slide_key] = random.randint(0, total_cat - 1)
                            st.rerun()

                    # Featured Card
                    active_item = catalog_results[c_idx]
                    with st.container(border=True):
                        yr = f" · {active_item['year']}" if active_item["year"] else ""
                        cr = f" · {active_item['creator']}" if active_item["creator"] else ""

                        st.markdown(f"### {active_item['title']}")
                        st.caption(f"{dom_singular}{yr}{cr}")

                        if active_item["tags"]:
                            t_html = " ".join([f"<code>{t}</code>" for t in active_item["tags"][:5]])
                            st.markdown(t_html, unsafe_allow_html=True)

                        if active_item["description"]:
                            desc_txt = active_item["description"][:160]
                            if len(active_item["description"]) > 160:
                                desc_txt += "…"
                            st.markdown(
                                f"<p style='font-size:0.85rem; line-height:1.45; color:{TEXT_MUTED}; margin:8px 0;'>"
                                f"{desc_txt}</p>",
                                unsafe_allow_html=True,
                            )

                        c_stars_sel, c_add_btn, c_ext_btn = st.columns([2, 3, 2])
                        with c_stars_sel:
                            rating_val = st.selectbox(
                                "Rating",
                                [5, 4, 3, 2, 1],
                                key=f"rate_{active_item['id']}",
                                label_visibility="collapsed",
                            )
                        with c_add_btn:
                            if st.button("Add to Library", key=f"btn_add_{active_item['id']}", type="primary", use_container_width=True):
                                with get_session() as sess:
                                    add_rating(sess, user_id, active_item["id"], rating_val)
                                st.toast(f"Saved {active_item['title']} ({rating_val}★)", icon="✅")
                                st.rerun()
                        with c_ext_btn:
                            site_name, site_icon, site_url = external_url(
                                dom_code, active_item["title"], active_item.get("creator", "")
                            )
                            st.link_button(
                                f"{site_icon} {site_name}",
                                site_url,
                                use_container_width=True,
                                help=f"Search on {site_name}",
                            )

                else:
                    # Compact List View
                    for it in catalog_results[:8]:
                        with st.container(border=True):
                            c_lt, c_la, c_ll = st.columns([3, 2, 1])
                            with c_lt:
                                yr = f" · {it['year']}" if it["year"] else ""
                                st.markdown(f"**{it['title']}**")
                                if it["creator"]:
                                    st.caption(f"{it['creator']}{yr}")
                            with c_la:
                                r_val = st.selectbox("Rating", [5, 4, 3, 2, 1], key=f"l_val_{it['id']}", label_visibility="collapsed")
                                if st.button("Add", key=f"l_btn_{it['id']}", use_container_width=True):
                                    with get_session() as sess:
                                        add_rating(sess, user_id, it["id"], r_val)
                                    st.toast(f"Added {it['title']}!", icon="✅")
                                    st.rerun()
                            with c_ll:
                                site_name, site_icon, site_url = external_url(
                                    dom_code, it["title"], it.get("creator", "")
                                )
                                st.link_button(site_icon, site_url, use_container_width=True, help=f"Open on {site_name}")

            # ── Custom Item Form ──
            with st.expander(f"Add custom {dom_singular.lower()} not in catalog", expanded=False):
                with st.form(key=f"form_custom_{dom_code}"):
                    c_title = st.text_input("Title *", key=f"c_title_{dom_code}").strip()
                    c_creator = st.text_input(dom_creator_label, key=f"c_creator_{dom_code}").strip()
                    c_year = st.number_input("Year", min_value=1900, max_value=2030, value=2022, step=1, key=f"c_year_{dom_code}")
                    c_tags = st.multiselect("Tags (pick 2-5):", sorted(VOCAB), key=f"c_tags_{dom_code}")
                    c_rating = st.slider("Rating", 1, 5, 5, key=f"c_rate_{dom_code}")
                    submitted = st.form_submit_button(f"Save {dom_singular}", use_container_width=True)

                    if submitted:
                        if not c_title:
                            st.error("Please enter a title.")
                        elif not c_tags:
                            st.error("Please select at least one tag.")
                        else:
                            try:
                                with get_session() as sess:
                                    new_it = add_custom_item(
                                        session=sess,
                                        user_id=user_id,
                                        domain=dom_code,
                                        title=c_title,
                                        creator=c_creator,
                                        tags=c_tags,
                                        rating=c_rating,
                                        year=int(c_year) if c_year else None,
                                    )
                                st.toast(f"Added {new_it.title} to library!", icon="✅")
                                st.rerun()
                            except ValueError as err:
                                st.error(str(err))
