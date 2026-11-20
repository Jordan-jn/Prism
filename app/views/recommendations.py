"""Discover View — Clean, unslopified cross-domain recommendations."""
from urllib.parse import quote_plus
import streamlit as st
from src.config import MODEL_VERSION
from src.db import get_session
from src.feedback import record_feedback
from src.profile_service import add_rating, get_user_tags
from src.recommender import Recommender


def external_url(domain: str, title: str, creator: str = "") -> tuple[str, str, str]:
    """Return (site_name, emoji, url) for the given domain."""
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

# ── Color tokens ─────────────────────────────────────────────────────────────
TEXT_MUTED = "#94A3B8" if dark else "#64748B"
TEXT_BODY = "#CBD5E1" if dark else "#334155"
BORDER = "#1E293B" if dark else "#E2E8F0"
ACCENT_BG = "rgba(59,130,246,0.12)" if dark else "rgba(37,99,235,0.08)"
ACCENT_BORDER = "rgba(59,130,246,0.25)" if dark else "rgba(37,99,235,0.18)"
MATCH_COLOR = "#93C5FD" if dark else "#2563EB"

# ── Page Header ──────────────────────────────────────────────────────────────
col_header, col_meta = st.columns([3, 1])
with col_header:
    st.title("Recommendations")
    st.caption("Cross-domain discovery across Games, Movies, and Music based on your shared tag profile.")

with col_meta:
    with get_session() as sess:
        user_tags = get_user_tags(sess, user_id)
    if user_tags:
        st.markdown(
            f"<div style='text-align:right; padding-top:14px;'>"
            f"<span style='font-size:0.8rem; color:{TEXT_MUTED}; font-weight:500;'>"
            f"Taste Profile · {len(user_tags)} tags</span></div>",
            unsafe_allow_html=True,
        )

# ── Domain Filter Bar ────────────────────────────────────────────────────────
filter_col, count_col = st.columns([2, 3])
with filter_col:
    selected_domain = st.segmented_control(
        "Domain",
        options=["All Domains", "Games", "Movies", "Music"],
        default="All Domains",
        label_visibility="collapsed",
    )

domain_map = {"All Domains": None, "Games": "game", "Movies": "movie", "Music": "music"}
filter_val = domain_map.get(selected_domain)

# ── Cached Recommender Model ─────────────────────────────────────────────────
@st.cache_resource
def get_cached_recommender() -> Recommender:
    return Recommender()


rec = get_cached_recommender()

with get_session() as sess:
    recommendations = rec.recommend(
        sess, user_id=user_id, domain=filter_val, k=100, min_score=0.30
    )
    is_fallback = False
    if not recommendations:
        recommendations = rec.recommend(
            sess, user_id=user_id, domain=filter_val, k=12, min_score=0.0
        )
        is_fallback = True

with count_col:
    if recommendations:
        lbl = "matches ≥ 30%" if not is_fallback else "best available"
        st.markdown(
            f"<div style='text-align:right; padding-top:6px; font-size:0.825rem; font-weight:600; color:{TEXT_MUTED};'>"
            f"✦ Showing {len(recommendations)} {lbl}</div>",
            unsafe_allow_html=True,
        )

st.markdown("---")

# ── Main Content Grid: Feed (Left) + Similar Profiles (Right) ────────────────
col_feed, col_side = st.columns([3, 1], gap="large")

with col_feed:
    if not recommendations:
        st.markdown(
            f"""
            <div style='
                padding: 48px 24px;
                text-align: center;
                border: 1px dashed {BORDER};
                border-radius: 12px;
                margin-top: 16px;
            '>
                <div style='font-size: 2rem; margin-bottom: 8px;'>✦</div>
                <div style='font-size: 1.05rem; font-weight: 600; color: {TEXT_BODY}; margin-bottom: 6px;'>
                    Taste profile not yet established
                </div>
                <div style='font-size: 0.85rem; color: {TEXT_MUTED};'>
                    Head to <strong>My Profile</strong> and rate a few titles or write a taste description
                    to unlock personalized cross-domain recommendations.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        domain_badges = {
            "game": ("🎮 GAME", "#3B82F6"),
            "movie": ("🎬 MOVIE", "#8B5CF6"),
            "music": ("🎵 MUSIC", "#EC4899"),
        }

        for idx, item in enumerate(recommendations):
            badge_text, badge_color = domain_badges.get(item["domain"], ("✦ MEDIA", "#3B82F6"))
            match_pct = int(item["score"] * 100)

            with st.container(border=True):
                # ── Card Header: Domain Tag + Match Score ──
                top_l, top_r = st.columns([4, 1])
                with top_l:
                    year_str = f" · {item['year']}" if item["year"] else ""
                    creator_str = f" · {item['creator']}" if item["creator"] else ""
                    st.markdown(
                        f"<span style='font-size:0.75rem; font-weight:700; color:{badge_color}; "
                        f"letter-spacing:0.05em; text-transform:uppercase;'>{badge_text}{year_str}{creator_str}</span>",
                        unsafe_allow_html=True,
                    )
                with top_r:
                    st.markdown(
                        f"<div style='text-align:right;'>"
                        f"<span style='font-size:0.8rem; font-weight:700; color:{MATCH_COLOR}; "
                        f"background:{ACCENT_BG}; border:1px solid {ACCENT_BORDER}; "
                        f"padding:2px 8px; border-radius:9999px;'>{match_pct}% match</span></div>",
                        unsafe_allow_html=True,
                    )

                # ── Title & Description ──
                st.markdown(f"### {item['title']}")
                if item["description"]:
                    desc_text = item["description"][:180] + ("…" if len(item["description"]) > 180 else "")
                    st.markdown(
                        f"<p style='font-size:0.875rem; line-height:1.5; color:{TEXT_MUTED}; margin:4px 0 10px;'>"
                        f"{desc_text}</p>",
                        unsafe_allow_html=True,
                    )

                # ── Shared Tags ──
                if item["shared_tags"]:
                    tags_html = " ".join([f"<code>{t}</code>" for t in item["shared_tags"]])
                    st.markdown(
                        f"<div style='margin-bottom:10px; font-size:0.8rem;'>"
                        f"<span style='color:{TEXT_MUTED}; margin-right:6px;'>Shared tags:</span>"
                        f"{tags_html}</div>",
                        unsafe_allow_html=True,
                    )

                # ── Action Toolbar ──
                site_name, site_icon, site_url = external_url(
                    item["domain"], item["title"], item.get("creator", "")
                )
                b_rel, b_dsm, b_rate, b_link = st.columns([1, 1, 2, 1])

                with b_rel:
                    if st.button("Relevant", key=f"like_{item['item_id']}_{idx}", use_container_width=True):
                        with get_session() as sess:
                            record_feedback(sess, user_id, item["item_id"], thumbs=1, model_version=MODEL_VERSION)
                        st.toast("Marked as relevant!", icon="👍")
                        st.rerun()

                with b_dsm:
                    if st.button("Dismiss", key=f"dislike_{item['item_id']}_{idx}", use_container_width=True):
                        with get_session() as sess:
                            record_feedback(sess, user_id, item["item_id"], thumbs=-1, model_version=MODEL_VERSION)
                        st.toast("Item dismissed from future results.", icon="🚫")
                        st.rerun()

                with b_rate:
                    with st.popover("Rate & Save", use_container_width=True):
                        st.markdown(f"**{item['title']}**")
                        st.caption("Assign your rating to add to your library.")
                        stars = st.slider("Rating", 1, 5, 5, key=f"pop_star_{item['item_id']}_{idx}")
                        if st.button("Save Rating", key=f"pop_btn_{item['item_id']}_{idx}", type="primary", use_container_width=True):
                            with get_session() as sess:
                                add_rating(sess, user_id, item["item_id"], stars)
                            st.toast(f"Saved {item['title']} to your library!", icon="⭐")
                            st.rerun()

                with b_link:
                    st.link_button(
                        f"{site_icon} {site_name}",
                        site_url,
                        use_container_width=True,
                        help=f"Search on {site_name}",
                    )

# ── Sidebar: Similar Taste Members ──────────────────────────────────────────
with col_side:
    st.markdown("#### Similar Taste")
    st.caption("Public members with overlapping taste tags.")

    with get_session() as sess:
        sim_users = rec.similar_users(sess, user_id=user_id, k=5)

    if not sim_users:
        st.markdown(
            f"<div style='padding:20px 14px; border:1px dashed {BORDER}; border-radius:8px; "
            f"text-align:center; font-size:0.8rem; color:{TEXT_MUTED};'>"
            f"No similar profiles found yet.</div>",
            unsafe_allow_html=True,
        )
    else:
        for u in sim_users:
            sim_pct = int(u["similarity"] * 100)
            with st.container(border=True):
                st.markdown(f"**{u['username']}**")
                # Similarity bar
                st.markdown(
                    f"<div style='background:{BORDER}; border-radius:9999px; height:4px; margin:4px 0 6px;'>"
                    f"<div style='width:{max(sim_pct, 10)}%; background:#3B82F6; border-radius:9999px; height:4px;'></div>"
                    f"</div>"
                    f"<span style='font-size:0.75rem; color:{TEXT_MUTED};'>{sim_pct}% taste overlap</span>",
                    unsafe_allow_html=True,
                )
                if u["shared_tags"]:
                    tags_html = " ".join([f"<code>{t}</code>" for t in u["shared_tags"][:3]])
                    st.markdown(tags_html, unsafe_allow_html=True)
