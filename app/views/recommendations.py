"""Discover View — PRISM Editorial Design System (Fraunces & Inter Tight)."""
import html
from urllib.parse import quote_plus
import streamlit as st
from sqlalchemy import func

from src.collab_recommender import CollaborativeRecommender
from src.config import CF_MODEL_VERSION, MODEL_VERSION
from src.db import get_session
from src.feedback import record_feedback
from src.models import Item, Rating
from src.profile_service import add_rating
from src.recommender import Recommender


def external_url(domain: str, title: str, creator: str = "") -> tuple[str, str]:
    """Return (site_name, url) for external media search."""
    q = quote_plus(f"{title} {creator}".strip())
    if domain == "game":
        return "Steam", f"https://store.steampowered.com/search/?term={q}"
    elif domain == "movie":
        return "IMDb", f"https://www.imdb.com/find/?q={q}"
    else:
        return "Spotify", f"https://open.spotify.com/search/{quote_plus(title)}"


def get_meta_icon_svg(domain: str) -> str:
    """Return clean 14px Lucide SVG icon with 1.5px stroke."""
    if domain == "game":
        return '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px;margin-right:4px;"><line x1="6" x2="10" y1="12" y2="12"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="15" x2="15.01" y1="13" y2="13"/><line x1="18" x2="18.01" y1="11" y2="11"/><rect width="20" height="12" x="2" y="6" rx="6"/></svg>'
    elif domain == "movie":
        return '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px;margin-right:4px;"><rect width="20" height="20" x="2" y="2" rx="2.18"/><line x1="7" x2="7" y1="2" y2="22"/><line x1="17" x2="17" y1="2" y2="22"/><line x1="2" x2="22" y1="12" y2="12"/><line x1="2" x2="7" y1="7" y2="7"/><line x1="2" x2="7" y1="17" y2="17"/><line x1="17" x2="22" y1="17" y2="17"/><line x1="17" x2="22" y1="7" y2="7"/></svg>'
    else:
        return '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px;margin-right:4px;"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>'


user_id = st.session_state["user_id"]
username = st.session_state.get("username", "User")

# ── 1. Page Header & Engine Selector ─────────────────────────────────────────
st.markdown('<h1 class="page-title">For You</h1>', unsafe_allow_html=True)

engine_options = ["tfidf", "svd"]
engine_labels = {
    "tfidf": "Tag Match (TF-IDF)",
    "svd": "Collaborative ML (SVD)",
}
if "reco_engine_mode" not in st.session_state:
    st.session_state["reco_engine_mode"] = "tfidf"

chosen_engine = st.segmented_control(
    "Recommendation Engine",
    options=engine_options,
    format_func=lambda m: engine_labels[m],
    default="tfidf",
    key="reco_engine_ctrl",
    label_visibility="collapsed",
    required=True,
    bind="query-params",
)

engine_mode = chosen_engine or "tfidf"
st.session_state["reco_engine_mode"] = engine_mode
active_model_version = CF_MODEL_VERSION if engine_mode == "svd" else MODEL_VERSION

if engine_mode == "svd":
    st.markdown(
        '<div class="page-subtitle">'
        'Recommendations learned from user rating patterns (TruncatedSVD, no tags used).'
        '</div>',
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        '<div class="page-subtitle">'
        'Recommendations across games, movies, and music based on your taste profile.'
        '</div>',
        unsafe_allow_html=True,
    )


# ── 2. Cached Models & Data Retrieval ────────────────────────────────────────
@st.cache_resource
def get_cached_recommender() -> Recommender:
    return Recommender()


@st.cache_resource
def get_cached_collab_recommender(ratings_signature: tuple[int, int, str, int]) -> CollaborativeRecommender:
    with get_session() as s:
        model = CollaborativeRecommender(n_components=16)
        model.fit(s)
        return model


rec = get_cached_recommender()
collab = None
collab_diag = None

with get_session() as sess:
    if engine_mode == "svd":
        r_count, r_sum, r_max_ts = sess.query(
            func.count(Rating.user_id),
            func.coalesce(func.sum(Rating.value), 0),
            func.max(Rating.created_at),
        ).one()
        item_count = sess.query(func.count(Item.id)).scalar() or 0
        ratings_sig = (int(r_count or 0), int(r_sum or 0), str(r_max_ts or ""), int(item_count))
        collab = get_cached_collab_recommender(ratings_sig)
        collab_diag = collab.get_user_diagnostic(sess, user_id)

        all_recs = collab.recommend(sess, user_id=user_id, domain=None, k=100, min_score=0.01)
        seen_ids = {r["item_id"] for r in all_recs}
        for dom in ["game", "movie", "music"]:
            dom_count = sum(1 for r in all_recs if r["domain"] == dom)
            if dom_count < 3:
                extras = collab.recommend(
                    sess, user_id=user_id, domain=dom, k=5, min_score=0.005
                )
                for item in extras:
                    if item["item_id"] not in seen_ids:
                        all_recs.append(item)
                        seen_ids.add(item["item_id"])
    else:
        # Fetch broad pool across all domains — low threshold to ensure cross-domain results
        all_recs = rec.recommend(sess, user_id=user_id, domain=None, k=100, min_score=0.05)
        if not all_recs:
            all_recs = rec.recommend(sess, user_id=user_id, domain=None, k=30, min_score=0.0)

        # Guarantee at least some results from each domain if available
        seen_ids = {r["item_id"] for r in all_recs}
        for dom in ["game", "movie", "music"]:
            dom_count = sum(1 for r in all_recs if r["domain"] == dom)
            if dom_count < 3:
                extras = rec.recommend(
                    sess, user_id=user_id, domain=dom, k=5, min_score=0.0
                )
                for item in extras:
                    if item["item_id"] not in seen_ids:
                        all_recs.append(item)
                        seen_ids.add(item["item_id"])

# ── 3. Filter Row with Dynamic Counts ────────────────────────────────────────
all_cnt = len(all_recs)
games_cnt = sum(1 for it in all_recs if it["domain"] == "game")
movies_cnt = sum(1 for it in all_recs if it["domain"] == "movie")
music_cnt = sum(1 for it in all_recs if it["domain"] == "music")

chip_all = f"All {all_cnt}"
chip_games = f"Games {games_cnt}"
chip_movies = f"Movies {movies_cnt}"
chip_music = f"Music {music_cnt}"

filter_col, count_col = st.columns([3, 1])
with filter_col:
    selected_chip = st.segmented_control(
        "Filter by domain",
        options=[chip_all, chip_games, chip_movies, chip_music],
        default=chip_all,
        key=f"domain_filter_{engine_mode}",
        label_visibility="collapsed",
    )

domain_lookup = {
    chip_all: None,
    chip_games: "game",
    chip_movies: "movie",
    chip_music: "music",
}
active_domain = domain_lookup.get(selected_chip)

# Filter items according to active segmented chip
if active_domain:
    active_recs = [it for it in all_recs if it["domain"] == active_domain]
else:
    active_recs = all_recs

with count_col:
    st.markdown(
        f'<div class="pick-count">{len(active_recs)} picks</div>',
        unsafe_allow_html=True,
    )

st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

# ── 4. Main Grid: Feed (Left) + Right Column (Taste & Similar) ───────────────
col_feed, col_side = st.columns([3, 1], gap="large")

with col_feed:
    if not active_recs:
        if engine_mode == "svd" and collab_diag is not None:
            if collab_diag["user_rating_count"] == 0:
                empty_title = "No ratings yet"
                empty_desc = (
                    "Rate a few titles in My Profile to use Collaborative ML, "
                    "or switch to Tag Match (TF-IDF) for description-based matches."
                )
            elif collab_diag["crowd_overlap_count"] == 0:
                empty_title = "Not enough shared ratings yet"
                empty_desc = (
                    "None of your rated titles have been rated by other users yet. "
                    "Rate 1–2 popular titles in My Profile (e.g. Inception, GTA V, or Terraria), "
                    "or switch to Tag Match (TF-IDF)."
                )
            else:
                empty_title = "No unrated matches in this category"
                empty_desc = "Try switching to All or rating a few more titles."
        else:
            empty_title = "Your profile is still empty"
            empty_desc = "Add a taste description or rate a few titles in My Profile to see recommendations."

        st.markdown(
            f"""
            <div class="empty-state-card">
                <div class="empty-state-title">{empty_title}</div>
                <div class="empty-state-desc">{empty_desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        # Rescale scores so top result = 100%, rest are relative
        max_score = max((item["score"] for item in active_recs), default=1.0)
        if max_score <= 0:
            max_score = 1.0

        # High-performance batching: render top 25 picks initially to keep reloads instant
        display_limit_key = f"feed_limit_{engine_mode}_{active_domain or 'all'}"
        feed_limit = st.session_state.get(display_limit_key, 25)
        visible_recs = active_recs[:feed_limit]

        for idx, item in enumerate(visible_recs):
            match_pct = int((item["score"] / max_score) * 100)
            score_tier = "high" if match_pct >= 80 else ("mid" if match_pct >= 60 else "low")

            # Metadata line
            icon_svg = get_meta_icon_svg(item["domain"])
            dom_upper = item["domain"].upper()
            year_part = f" · {item['year']}" if item.get("year") else ""
            creator_part = f" · {item['creator']}" if item.get("creator") else ""
            meta_str = html.escape(f"{dom_upper}{year_part}{creator_part}")
            safe_title = html.escape(str(item["title"]))

            # Genres line
            all_tags = item.get("all_tags", [])
            genres_str = html.escape(" · ".join(t.capitalize() for t in all_tags[:4]) if all_tags else dom_upper)

            # Matches explanation line (Tag Match vs SVD Collaborative ML)
            if engine_mode == "svd":
                crowd_cnt = int(item.get("crowd_ratings", 0))
                rating_word = "rating" if crowd_cnt == 1 else "ratings"
                why_html = (
                    f'<div class="rec-why">'
                    f'Based on <b>{crowd_cnt}</b> user {rating_word} (no tags used)'
                    f'</div>'
                )
            else:
                shared_tags = item.get("shared_tags", [])
                if shared_tags:
                    bold_tags = ", ".join(f"<b>{html.escape(str(t))}</b>" for t in shared_tags)
                    why_html = f'<div class="rec-why">Shared tags: {bold_tags}</div>'
                else:
                    why_html = '<div class="rec-why">Matches your profile</div>'

            # External platform link
            site_name, site_url = external_url(item["domain"], item["title"], item.get("creator", ""))
            safe_site_name = html.escape(site_name)
            safe_site_url = html.escape(site_url, quote=True)

            # Single Recommendation Card Container
            with st.container(key=f"card_{engine_mode}_{item['item_id']}_{idx}"):
                # Top half: metadata, title, genres, match line, score
                card_top_html = f"""
                <div class="rec-top">
                    <div>
                        <div class="rec-meta">{icon_svg}{meta_str}</div>
                        <h3 class="rec-title">{safe_title}</h3>
                        <div class="rec-genres">{genres_str}</div>
                        {why_html}
                    </div>
                    <div class="rec-score {score_tier}">
                        {match_pct}%
                        <span>match</span>
                    </div>
                </div>
                """
                st.markdown(card_top_html, unsafe_allow_html=True)

                # Action row: primary button (+ Add to library), icon actions, text link
                with st.container(key=f"actions_{engine_mode}_{item['item_id']}_{idx}"):
                    c_add, c_rel, c_dsm, c_link = st.columns(
                        [200, 56, 56, 120],
                        vertical_alignment="center",
                    )

                    with c_add:
                        with st.popover("+ Add to library", type="primary", width="content"):
                            st.markdown(f"**{item['title']}**")
                            st.caption("Select your rating to save to your library:")
                            stars = st.select_slider(
                                "Rating",
                                options=[1, 2, 3, 4, 5],
                                value=4,
                                key=f"pop_star_{engine_mode}_{item['item_id']}_{idx}",
                            )
                            if st.button(
                                "Confirm rating",
                                key=f"pop_btn_{engine_mode}_{item['item_id']}_{idx}",
                                type="primary",
                                use_container_width=True,
                            ):
                                with get_session() as sess:
                                    add_rating(sess, user_id, item["item_id"], stars)
                                st.toast(f"Saved {item['title']}", icon=":material/check:")
                                st.rerun()

                    with c_rel:
                        if st.button(
                            "",
                            icon=":material/thumb_up:",
                            key=f"like_{engine_mode}_{item['item_id']}_{idx}",
                            help="More like this",
                        ):
                            with get_session() as sess:
                                record_feedback(
                                    sess,
                                    user_id,
                                    item["item_id"],
                                    thumbs=1,
                                    model_version=active_model_version,
                                )
                            st.toast("Marked as relevant", icon=":material/thumb_up:")
                            st.rerun()

                    with c_dsm:
                        if st.button(
                            "",
                            icon=":material/close:",
                            key=f"dislike_{engine_mode}_{item['item_id']}_{idx}",
                            help="Not interested",
                        ):
                            with get_session() as sess:
                                record_feedback(
                                    sess,
                                    user_id,
                                    item["item_id"],
                                    thumbs=-1,
                                    model_version=active_model_version,
                                )
                            st.toast("Not interested", icon=":material/close:")
                            st.rerun()

                    with c_link:
                        st.markdown(
                            f'<div class="rec-link-col">'
                            f'<a class="rec-link" href="{safe_site_url}" target="_blank" rel="noopener noreferrer">{safe_site_name} ↗</a>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

        if len(active_recs) > feed_limit:
            st.markdown("<div style='margin-top:12px;'></div>", unsafe_allow_html=True)
            if st.button(
                f"Show more ({feed_limit} of {len(active_recs)} shown)",
                key=f"load_more_{engine_mode}_{active_domain or 'all'}",
                use_container_width=True,
            ):
                st.session_state[display_limit_key] = feed_limit + 25
                st.rerun()

# ── 5. Right Column: Your Taste & Similar Taste ──────────────────────────────
with col_side:
    if engine_mode == "svd" and collab is not None and collab_diag is not None:
        st.markdown('<div class="taste-section-title">Model Info (SVD)</div>', unsafe_allow_html=True)
        var_pct = int(round(collab_diag["explained_variance"] * 100))
        st.markdown(
            f"""
            <div style="font-size:13px; line-height:1.6; margin-bottom:16px;">
                <div><b>Method:</b> TruncatedSVD ({collab_diag['n_components']} factors)</div>
                <div><b>Matrix:</b> {collab_diag['n_users']} users × {collab_diag['n_items']} items</div>
                <div><b>Ratings used:</b> {collab_diag['n_ratings']} ({var_pct}% variance)</div>
                <div><b>Your overlap:</b> {collab_diag['crowd_overlap_count']} / {collab_diag['user_rating_count']} rated</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="taste-section-title taste-similar-title">Similar Users</div>', unsafe_allow_html=True)
        with get_session() as sess:
            sim_users = collab.similar_users(sess, user_id=user_id, k=10)

        if not sim_users:
            st.caption("Rate 1–2 popular titles to find users with similar ratings.")
        else:
            for u in sim_users:
                sim_pct = int(u["similarity"] * 100)
                common_cnt = u.get("common_ratings", 0)
                sub_str = (
                    f"{common_cnt} shared rating(s)"
                    if common_cnt > 0
                    else "Similar rating pattern"
                )
                safe_uname = html.escape(str(u["username"]))
                st.markdown(
                    f"""
                    <div class="twin-row">
                        <div class="twin-header">
                            <span class="twin-name">{safe_uname}</span>
                            <span class="twin-pct">{sim_pct}% overlap</span>
                        </div>
                        <div class="twin-bar-bg">
                            <div class="twin-bar-fill" style="width: {max(sim_pct, 4)}%;"></div>
                        </div>
                        <div class="twin-tags">{sub_str}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
    else:
        with get_session() as sess:
            # Full taste profile: description tags + tags learned from 3+ star ratings
            all_taste_tags = rec.get_user_taste_tags(sess, user_id)
            user_tags = sorted(list(all_taste_tags))

        st.markdown(f'<div class="taste-section-title">Your taste ({len(user_tags)})</div>', unsafe_allow_html=True)
        if user_tags:
            chips_html = "".join([f'<span class="taste-chip">{html.escape(str(t))}</span>' for t in user_tags])
            st.markdown(f'<div class="taste-chips-container">{chips_html}</div>', unsafe_allow_html=True)
        else:
            st.caption("No tags yet. Build your profile in My Profile.")

        st.markdown('<div class="taste-section-title taste-similar-title">Similar Taste</div>', unsafe_allow_html=True)
        with get_session() as sess:
            sim_users = rec.similar_users(sess, user_id=user_id, k=10)

        if not sim_users:
            st.caption("No public members with overlapping taste tags yet.")
        else:
            for u in sim_users:
                sim_pct = int(u["similarity"] * 100)
                shared_tags_str = html.escape(", ".join(u["shared_tags"]) if u.get("shared_tags") else "Shared profile vibes")
                safe_uname = html.escape(str(u["username"]))
                st.markdown(
                    f"""
                    <div class="twin-row">
                        <div class="twin-header">
                            <span class="twin-name">{safe_uname}</span>
                            <span class="twin-pct">{sim_pct}% overlap</span>
                        </div>
                        <div class="twin-bar-bg">
                            <div class="twin-bar-fill" style="width: {max(sim_pct, 4)}%;"></div>
                        </div>
                        <div class="twin-tags">{shared_tags_str}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
