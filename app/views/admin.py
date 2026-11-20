"""Admin Control Center: System counts, user monitoring, and catalog CMS."""
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import pandas as pd
import streamlit as st
from sqlalchemy import func

from src.auth import delete_account, is_admin_user
from src.config import ITEMS_CSV
from src.db import get_session
from src.models import Feedback, Item, ItemTag, Profile, Rating, Tag, User, UserTag
from src.tags import VOCAB

# ── 1. Access Control Gate ───────────────────────────────────────────────────
current_user = st.session_state.get("username", "")
if not is_admin_user(current_user):
    st.error("⛔ Access restricted to system administrators.")
    st.stop()

# ── 2. Page Header ───────────────────────────────────────────────────────────
st.markdown('<h1 class="page-title">Admin Control Center</h1>', unsafe_allow_html=True)
st.markdown(
    '<div class="page-subtitle">'
    'Platform oversight, user activity monitoring, and catalog content management.'
    '</div>',
    unsafe_allow_html=True,
)

# ── 3. System Counts (KPI Cards) ─────────────────────────────────────────────
with get_session() as sess:
    total_users = sess.query(func.count(User.id)).scalar() or 0
    total_ratings = sess.query(func.count(Rating.user_id)).scalar() or 0
    total_feedback = sess.query(func.count(Feedback.id)).scalar() or 0
    total_items = sess.query(func.count(Item.id)).scalar() or 0

    game_count = sess.query(func.count(Item.id)).filter(Item.domain == "game").scalar() or 0
    movie_count = sess.query(func.count(Item.id)).filter(Item.domain == "movie").scalar() or 0
    music_count = sess.query(func.count(Item.id)).filter(Item.domain == "music").scalar() or 0

kpi_c1, kpi_c2, kpi_c3, kpi_c4 = st.columns(4)

with kpi_c1:
    st.markdown(
        f"""
        <div class="stat-card">
            <div class="stat-number">{total_users}</div>
            <div class="stat-label">Registered Users</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with kpi_c2:
    st.markdown(
        f"""
        <div class="stat-card">
            <div class="stat-number">{total_ratings}</div>
            <div class="stat-label">Total Ratings Given</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with kpi_c3:
    st.markdown(
        f"""
        <div class="stat-card">
            <div class="stat-number">{total_items}</div>
            <div class="stat-label">Catalog Items ({game_count}G · {movie_count}M · {music_count}T)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with kpi_c4:
    st.markdown(
        f"""
        <div class="stat-card">
            <div class="stat-number">{len(VOCAB)}</div>
            <div class="stat-label">Shared Semantic Tags</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

# ── 4. User Monitoring & Catalog Management Tabs ─────────────────────────────
tab_users, tab_catalog = st.tabs(["👥 User Monitoring", "➕ Add Title to Catalog"])

# ── TAB 1: User Monitoring ───────────────────────────────────────────────────
with tab_users:
    st.markdown("### Platform Users & Activity")
    st.caption("Real-time audit of registered accounts and their engagement across the platform.")

    search_user = st.text_input("🔍 Search user by username", placeholder="Filter by username…", label_visibility="collapsed")

    with get_session() as sess:
        query = (
            sess.query(
                User.id,
                User.username,
                User.is_public,
                User.created_at,
                func.count(Rating.item_id).label("ratings_count")
            )
            .outerjoin(Rating, Rating.user_id == User.id)
            .group_by(User.id)
            .order_by(User.created_at.desc())
        )
        if search_user:
            query = query.filter(User.username.ilike(f"%{search_user.strip()}%"))
        user_rows = query.all()

    if user_rows:
        data = []
        for uid, uname, is_pub, created, r_cnt in user_rows:
            date_str = created.strftime("%Y-%m-%d %H:%M") if created else "—"
            visibility = "🌐 Public" if is_pub else "🔒 Private"
            role = "🛡️ Admin" if is_admin_user(uname) else "👤 Member"
            data.append({
                "User ID": uid,
                "Username": uname,
                "Role": role,
                "Items Rated": r_cnt,
                "Profile": visibility,
                "Joined On": date_str,
            })
        df_users = pd.DataFrame(data)
        st.dataframe(df_users, use_container_width=True, hide_index=True)
        st.caption(f"Showing {len(df_users)} user accounts.")

        st.markdown("---")
        st.markdown("#### 🗑️ Remove User Account")
        st.caption("Permanently delete a user account from the system. This safely cascades and removes all their ratings, tags, and profile data.")

        deletable_users = [u for u in user_rows if not is_admin_user(u[1])]
        if deletable_users:
            user_options = {u[0]: f"{u[1]} (ID: {u[0]} · {u[4]} ratings)" for u in deletable_users}
            col_sel, col_btn = st.columns([3, 1])
            with col_sel:
                target_uid = st.selectbox(
                    "Select user to delete",
                    options=list(user_options.keys()),
                    format_func=lambda x: user_options[x],
                    label_visibility="collapsed",
                )
            with col_btn:
                btn_delete = st.button("🗑️ Delete Account", type="primary", use_container_width=True)

            if btn_delete and target_uid:
                target_name = user_options[target_uid].split()[0]
                with get_session() as sess:
                    success = delete_account(sess, target_uid)
                if success:
                    st.toast(f"User '{target_name}' deleted successfully.", icon="✅")
                    st.success(f"User account '{target_name}' (ID: {target_uid}) was permanently deleted from the database.")
                    st.rerun()
                else:
                    st.error("Failed to delete user account.")
        else:
            st.info("No non-admin users available to delete.")
    else:
        st.info("No users match the search filter.")

# ── TAB 2: Add New Title to Catalog ──────────────────────────────────────────
with tab_catalog:
    st.markdown("### Add New Title to the Multi-Domain Catalog")
    st.caption("New entries are immediately vectorized into the shared semantic space and recommended across domains.")

    with st.form("admin_add_item_form", clear_on_submit=True):
        f_col1, f_col2 = st.columns([1, 2])
        with f_col1:
            in_domain = st.selectbox("Media Domain", options=["game", "movie", "music"], format_func=lambda d: {"game": "🎮 Game", "movie": "🎬 Movie", "music": "🎵 Music"}[d])
            in_year = st.number_input("Release Year", min_value=1950, max_value=2030, value=2024, step=1)
        with f_col2:
            in_title = st.text_input("Title *", placeholder="e.g. Interstellar, Elden Ring, Random Access Memories")
            in_creator = st.text_input("Creator / Studio / Artist", placeholder="e.g. Christopher Nolan, FromSoftware, Daft Punk")

        in_desc = st.text_area("Synopsis / Description", placeholder="Brief description of the work and its narrative vibe…", max_chars=500)
        in_tags = st.multiselect(
            "Assign Shared Semantic Tags (Select at least 2) *",
            options=VOCAB,
            default=[],
            help="Select mood, genre, and theme tags from the controlled 48-tag vocabulary.",
        )

        submitted = st.form_submit_button("🚀 Add to Catalog", use_container_width=True)

        if submitted:
            if not in_title.strip():
                st.error("Title cannot be empty.")
            elif len(in_tags) < 2:
                st.error("Please assign at least 2 tags from the controlled vocabulary.")
            else:
                with get_session() as sess:
                    new_item = Item(
                        domain=in_domain,
                        title=in_title.strip(),
                        creator=in_creator.strip(),
                        year=int(in_year) if in_year else None,
                        description=in_desc.strip(),
                        popularity=50.0,
                        source_id="admin_curated",
                    )
                    sess.add(new_item)
                    sess.flush()

                    for t_name in in_tags:
                        tag_obj = sess.query(Tag).filter(Tag.name == t_name).first()
                        if not tag_obj:
                            tag_obj = Tag(name=t_name)
                            sess.add(tag_obj)
                            sess.flush()
                        sess.add(ItemTag(item_id=new_item.id, tag_id=tag_obj.id, weight=1.0, source="admin"))

                    sess.commit()
                    new_id = new_item.id

                # Append to items.csv so TF-IDF cache immediately picks it up
                csv_path = Path(ITEMS_CSV)
                if csv_path.exists():
                    new_row = pd.DataFrame([{
                        "item_id": new_id,
                        "domain": in_domain,
                        "title": in_title.strip(),
                        "creator": in_creator.strip(),
                        "year": int(in_year) if in_year else "",
                        "description": in_desc.strip(),
                        "tags": " ".join(in_tags),
                        "popularity": 50.0,
                    }])
                    new_row.to_csv(csv_path, mode="a", header=False, index=False)

                # Clear cache so recommender reloads catalog on next query
                st.cache_resource.clear()

                st.success(f"✅ Successfully added '{in_title}' to the {in_domain.upper()} catalog with {len(in_tags)} tags! It is now live in the recommender.")
                st.rerun()
