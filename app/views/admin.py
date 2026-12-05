"""Admin Control Center: System counts, user monitoring, and catalog CMS."""
from datetime import datetime
import html
from pathlib import Path
from typing import List, Optional

import pandas as pd
import streamlit as st
from sqlalchemy import func

from src.auth import delete_account, is_admin_user
from src.config import ITEMS_CSV, MAX_CUSTOM_TITLE_CHARS
from src.db import get_session
from src.models import Feedback, Item, ItemTag, Profile, Rating, Tag, User, UserTag
from src.tags import VOCAB, validate_tags


def _sanitize_csv_cell(val: str) -> str:
    """Prevent Excel/spreadsheet CSV formula injection on exported strings."""
    s = (val or "").strip()
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s

# ── 1. Access Control Gate ───────────────────────────────────────────────────
current_user = st.session_state.get("username", "")
if not is_admin_user(current_user):
    st.error("Access restricted to administrators.")
    st.stop()

# ── 2. Page Header ───────────────────────────────────────────────────────────
st.markdown('<h1 class="page-title">Admin Dashboard</h1>', unsafe_allow_html=True)
st.markdown(
    '<div class="page-subtitle">'
    'Manage user accounts and add new titles to the catalog.'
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
tab_users, tab_catalog = st.tabs(["Users", "Add to Catalog"])

# ── TAB 1: User Monitoring ───────────────────────────────────────────────────
with tab_users:
    st.markdown("### Users & Activity")
    st.caption("Registered accounts and rating counts.")

    search_user = st.text_input("Search user by username", placeholder="Filter by username…", label_visibility="collapsed")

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
        table_rows = []
        for uid, uname, is_pub, created, r_cnt in user_rows:
            date_str = created.strftime("%Y-%m-%d %H:%M") if created else "—"
            is_admin = is_admin_user(uname)
            role_badge = '<span class="badge role-admin">Admin</span>' if is_admin else '<span class="badge role-member">Member</span>'
            pub_badge = '<span class="badge pub-public">Public</span>' if is_pub else '<span class="badge pub-private">Private</span>'
            safe_uname = html.escape(str(uname))
            table_rows.append(
                f"<tr>"
                f"<td class='col-id'>{int(uid)}</td>"
                f"<td class='col-user'><strong>{safe_uname}</strong></td>"
                f"<td class='col-role'>{role_badge}</td>"
                f"<td class='col-rated'>{int(r_cnt)}</td>"
                f"<td class='col-pub'>{pub_badge}</td>"
                f"<td class='col-date'>{html.escape(date_str)}</td>"
                f"</tr>"
            )

        table_html = f"""
        <div class="admin-table-container">
            <table class="admin-table">
                <thead>
                    <tr>
                        <th class="col-id">User ID</th>
                        <th class="col-user">Username</th>
                        <th class="col-role">Role</th>
                        <th class="col-rated">Items Rated</th>
                        <th class="col-pub">Profile</th>
                        <th class="col-date">Joined On</th>
                    </tr>
                </thead>
                <tbody>
                    {"".join(table_rows)}
                </tbody>
            </table>
        </div>
        """
        st.markdown(table_html, unsafe_allow_html=True)
        st.caption(f"Showing {len(user_rows)} user accounts.")

        st.markdown("---")
        st.markdown("#### Remove User Account")
        st.caption("Delete a user account along with all of its ratings, tags, and profile data.")

        deletable_users = [u for u in user_rows if not is_admin_user(u[1])]
        if deletable_users:
            user_options = {u[0]: f"{u[1]} (ID: {u[0]} · {u[4]} ratings)" for u in deletable_users}
            col_sel, col_btn = st.columns([3, 1], vertical_alignment="center")
            with col_sel:
                target_uid = st.selectbox(
                    "Select user to delete",
                    options=list(user_options.keys()),
                    format_func=lambda x: user_options[x],
                    label_visibility="collapsed",
                    key="admin_delete_user_select",
                )
            with col_btn:
                btn_delete = st.button("Delete Account", type="primary", use_container_width=True)

            confirm_admin_del = st.checkbox(
                "Confirm permanent deletion of the selected account",
                key="admin_confirm_delete",
            )

            if btn_delete and target_uid:
                if not confirm_admin_del:
                    st.warning("Please tick the confirmation checkbox before deleting a user.")
                else:
                    target_name = user_options[target_uid].split()[0]
                    with get_session() as sess:
                        success = delete_account(sess, target_uid)
                    if success:
                        st.toast(f"Deleted user '{target_name}'", icon=":material/check:")
                        st.success(f"User '{target_name}' (ID: {target_uid}) was deleted.")
                        st.rerun()
                    else:
                        st.error("Failed to delete user account.")
        else:
            st.info("No non-admin users available to delete.")
    else:
        st.info("No users match the search filter.")

# ── TAB 2: Add New Title to Catalog ──────────────────────────────────────────
with tab_catalog:
    st.markdown("### Add New Title")
    st.caption("New entries are saved to SQLite and added directly to the recommender catalog.")

    with st.form("admin_add_item_form", clear_on_submit=True):
        f_col1, f_col2 = st.columns([1, 2])
        with f_col1:
            in_domain = st.selectbox("Domain", options=["game", "movie", "music"], format_func=lambda d: {"game": "Game", "movie": "Movie", "music": "Music"}[d])
            in_year = st.number_input("Release Year", min_value=1950, max_value=2030, value=2024, step=1)
        with f_col2:
            in_title = st.text_input("Title *", max_chars=MAX_CUSTOM_TITLE_CHARS, placeholder="e.g. Interstellar, Elden Ring, Random Access Memories")
            in_creator = st.text_input("Creator / Studio / Artist", max_chars=MAX_CUSTOM_TITLE_CHARS, placeholder="e.g. Christopher Nolan, FromSoftware, Daft Punk")

        in_desc = st.text_area("Description", placeholder="Short summary or style notes…", max_chars=500)
        in_tags = st.multiselect(
            "Tags (select at least 2) *",
            options=VOCAB,
            default=[],
            help="Pick tags from the 48-tag vocabulary.",
        )

        submitted = st.form_submit_button("Add to Catalog", use_container_width=True)

        if submitted:
            valid_admin_tags = validate_tags(in_tags)
            if not in_title.strip():
                st.error("Title cannot be empty.")
            elif len(valid_admin_tags) < 2:
                st.error("Please assign at least 2 valid tags from the controlled vocabulary.")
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

                    for t_name in valid_admin_tags:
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
                        "title": _sanitize_csv_cell(in_title),
                        "creator": _sanitize_csv_cell(in_creator),
                        "year": int(in_year) if in_year else "",
                        "description": _sanitize_csv_cell(in_desc),
                        "tags": " ".join(valid_admin_tags),
                        "popularity": 50.0,
                    }])
                    new_row.to_csv(csv_path, mode="a", header=False, index=False)

                # Clear cache so recommender reloads catalog on next query
                st.cache_resource.clear()

                st.success(f"Added '{in_title}' to the {in_domain} catalog with {len(in_tags)} tags.")
                st.rerun()
