"""Main entrypoint for the Streamlit application using st.navigation."""
import importlib
from pathlib import Path
import sys

# Ensure project root (reco-project) is always in sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

# Hot-reload src modules once per server session (not on every rerun).
# Without this guard the reload loop re-executes pandas/sklearn module-level
# code on every browser refresh, adding ~1-2 s of cold-import overhead.
if not st.session_state.get("_src_reloaded"):
    for mod_name in list(sys.modules.keys()):
        if mod_name.startswith("src."):
            try:
                importlib.reload(sys.modules[mod_name])
            except Exception:
                pass
    st.session_state["_src_reloaded"] = True
from src.auth import ensure_admin_user, is_admin_user
from src.db import get_session, init_db, load_items
from src.models import User

st.set_page_config(
    page_title="PRISM · Discover",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Database Caching ─────────────────────────────────────────────────────────
@st.cache_resource
def setup_database() -> bool:
    init_db()
    load_items()
    with get_session() as sess:
        ensure_admin_user(sess)
    return True

setup_database()

# ── Session & Dark Mode Persistence (survives browser refresh) ───────────────
if "user_id" not in st.session_state:
    cached_username = st.query_params.get("u")
    if cached_username:
        with get_session() as sess:
            cached_user = sess.query(User).filter(User.username == cached_username).first()
            if cached_user:
                st.session_state["user_id"] = cached_user.id
                st.session_state["username"] = cached_user.username
                st.session_state["is_public"] = cached_user.is_public
            else:
                try:
                    st.query_params.clear()
                except Exception:
                    pass

# Keep persistent query parameters while logged in
if "username" in st.session_state:
    st.query_params["u"] = st.session_state["username"]

if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = st.query_params.get("dark") == "1"
else:
    st.query_params["dark"] = "1" if st.session_state.get("dark_mode", False) else "0"

# ── Stylesheet Loading (cached — avoids re-reading disk on every rerun) ──────
@st.cache_resource
def _load_css(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")

styles_dir = Path(__file__).parent.parent / "styles"
theme_css_path = styles_dir / "theme.css"
if theme_css_path.exists():
    st.markdown(f"<style>{_load_css(str(theme_css_path))}</style>", unsafe_allow_html=True)

if st.session_state.get("dark_mode", False):
    dark_css_path = styles_dir / "dark.css"
    if dark_css_path.exists():
        st.markdown(f"<style>{_load_css(str(dark_css_path))}</style>", unsafe_allow_html=True)

# ── Sidebar: Brand Wordmark at TOP ───────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="brand-wordmark">PRISM</div>', unsafe_allow_html=True)

# ── Determine navigation based on login session state ────────────────────────
if "user_id" not in st.session_state:
    login_page = st.Page("views/login.py", title="Sign In", icon=":material/login:", default=True)
    pg = st.navigation([login_page])
else:
    show_welcome = st.session_state.get("show_welcome", False)

    reco_page = st.Page("views/recommendations.py", title="For You", icon=":material/auto_awesome:", default=not show_welcome)
    profile_page = st.Page("views/profile.py", title="My Profile", icon=":material/account_circle:")
    settings_page = st.Page("views/settings.py", title="Settings", icon=":material/settings:")

    if show_welcome:
        welcome_page = st.Page("views/welcome.py", title="Get Started", icon=":material/explore:", default=True)
        pages = [welcome_page, reco_page, profile_page, settings_page]
    else:
        pages = [reco_page, profile_page, settings_page]

    # Admin Unified Access: add administrative dashboard if user has admin privileges
    if is_admin_user(st.session_state.get("username", "")):
        admin_page = st.Page("views/admin.py", title="Admin Dashboard", icon=":material/shield_person:")
        pages.append(admin_page)

    pg = st.navigation(pages)

# Render main page content and navigation
pg.run()

# ── Sidebar: User block at BOTTOM ────────────────────────────────────────────
if "username" in st.session_state:
    uname = st.session_state["username"]
    initials = uname[:2].upper()
    is_admin = is_admin_user(uname)
    status_label = "Administrator" if is_admin else "Signed in"
    status_color = "var(--accent, #2563EB)" if is_admin else "var(--text-muted, #8A8A93)"

    with st.sidebar:
        st.markdown(
            f"""
            <div style="margin-top: 24px; border-top: 1px solid var(--border-color, #E7E5E0); padding-top: 12px;">
                <div class="user-block">
                    <div class="user-avatar">{initials}</div>
                    <div>
                        <div class="user-name">{uname}</div>
                        <div class="user-status" style="color: {status_color}; font-weight: {'600' if is_admin else '400'};">{status_label}</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
