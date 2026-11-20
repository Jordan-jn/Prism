"""Main entrypoint for the Streamlit application using st.navigation."""
import sys
import importlib

# Hot-reload src modules during development
for mod_name in list(sys.modules.keys()):
    if mod_name.startswith("src."):
        try:
            importlib.reload(sys.modules[mod_name])
        except Exception:
            pass

import streamlit as st
from src.db import get_session, init_db, load_items
from src.models import User

st.set_page_config(
    page_title="PRISM · Taste & Discovery",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()
load_items()

# -----------------------------------------------------------------------------
# Session Persistence (restore login on page refresh)
# -----------------------------------------------------------------------------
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

# -----------------------------------------------------------------------------
# Clean, Professional UI Theme (Linear / Vercel / Apple Developer Style)
# -----------------------------------------------------------------------------
with st.sidebar:
    # ── PRISM brand ───────────────────────────────────────────────────────
    st.markdown(
        """
        <div style="padding: 10px 0 16px;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.2rem; color: #3B82F6;">◈</span>
                <span style="font-size: 1.15rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;">PRISM</span>
            </div>
            <div style="
                font-size: 0.68rem;
                letter-spacing: 0.05em;
                opacity: 0.5;
                margin-top: 3px;
            ">Cross-Domain Intelligence</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── User mini-card (only when logged in) ─────────────────────────────
    if "username" in st.session_state:
        uname    = st.session_state["username"]
        initials = uname[:2].upper()
        st.markdown(
            f"""
            <div style="
                display: flex; align-items: center; gap: 10px;
                padding: 8px 10px; border-radius: 8px;
                background: rgba(59,130,246,0.06);
                border: 1px solid rgba(59,130,246,0.15);
                margin-bottom: 12px;
            ">
                <div style="
                    width: 30px; height: 30px; border-radius: 6px;
                    background: #2563EB;
                    display: flex; align-items: center; justify-content: center;
                    font-size: 0.75rem; font-weight: 700; color: #fff;
                    flex-shrink: 0;
                ">{initials}</div>
                <div style="min-width: 0; flex: 1;">
                    <div style="font-size: 0.825rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{uname}</div>
                    <div style="font-size: 0.68rem; opacity: 0.5;">Active session</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # ── Appearance ───────────────────────────────────────────────────────
    st.markdown(
        "<div style='font-size:0.68rem; font-weight:600; letter-spacing:0.1em; "
        "text-transform:uppercase; opacity:0.4; margin-bottom:6px;'>Appearance</div>",
        unsafe_allow_html=True,
    )
    dark_mode = st.toggle(
        "Dark Mode",
        value=st.session_state.get("dark_mode", False),
        key="dark_mode_toggle",
    )
    st.session_state["dark_mode"] = dark_mode
    st.markdown("---")

if dark_mode:
    # Sophisticated Slate Dark Palette
    custom_css = """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
        letter-spacing: -0.011em !important;
    }
    .stApp {
        background-color: #0B0F17 !important;
        color: #E2E8F0 !important;
    }
    header, [data-testid="stHeader"] {
        background-color: #0B0F17 !important;
    }
    [data-testid="stSidebar"] {
        background-color: #0F1626 !important;
        border-right: 1px solid #1E293B !important;
    }
    /* ── Headings ── */
    h1, h2, h3, h4, h5, h6,
    [data-testid="stHeadingWithActionElements"] * {
        color: #F8FAFC !important;
        font-weight: 600 !important;
        letter-spacing: -0.025em !important;
        text-wrap: balance !important;
    }
    /* ── Body text ── */
    p, span, div, li,
    [data-testid="stWidgetLabel"] *,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stText"] {
        color: #CBD5E1 !important;
        text-wrap: pretty !important;
    }
    /* ── Tabular numbers for stats, metrics, years, match percentages ── */
    [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"],
    code,
    span:has(> b),
    div[style*="font-weight:700"],
    div[style*="font-weight: 700"],
    div[style*="font-weight:800"],
    div[style*="font-weight: 800"] {
        font-variant-numeric: tabular-nums !important;
        font-feature-settings: "tnum" 1 !important;
    }
    /* ── Captions ── */
    small,
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] * {
        color: #94A3B8 !important;
        font-size: 0.85rem !important;
    }
    /* ── Form labels ── */
    label, .stTextInput label, .stTextArea label,
    .stSelectbox label, .stMultiSelect label,
    .stSlider label, .stNumberInput label,
    [data-testid="stWidgetLabel"] {
        color: #CBD5E1 !important;
    }
    /* ── Radio & checkbox labels ── */
    [data-testid="stRadio"] label p,
    [data-testid="stRadio"] span,
    [data-testid="stCheckbox"] label p,
    [data-testid="stToggle"] p,
    [data-testid="stToggle"] span {
        color: #CBD5E1 !important;
    }
    /* ── Slider ── */
    [data-testid="stSlider"] *,
    .stSlider p,
    [data-testid="stSlider"] [data-testid="stWidgetLabel"],
    [data-testid="stSlider"] span {
        color: #CBD5E1 !important;
    }
    /* ── Selectbox / dropdown ── */
    [data-baseweb="select"] *,
    [data-baseweb="option"],
    [data-baseweb="option"] *,
    .stSelectbox [data-baseweb="select"] div {
        color: #F8FAFC !important;
        background-color: #111827 !important;
    }
    /* ── Multiselect tags ── */
    [data-baseweb="tag"] {
        background-color: #1E3A5F !important;
        color: #93C5FD !important;
    }
    [data-baseweb="tag"] span {
        color: #93C5FD !important;
    }
    /* ── Number input ── */
    [data-testid="stNumberInput"] input {
        color: #F8FAFC !important;
        background-color: #111827 !important;
    }
    /* ── Metric ── */
    [data-testid="stMetricValue"],
    [data-testid="stMetricLabel"],
    [data-testid="stMetricDelta"] {
        color: #F8FAFC !important;
    }
    /* ── Alert banners (info / warning / error / success) ── */
    [data-testid="stAlert"] p,
    [data-testid="stAlert"] span,
    [data-testid="stAlert"] div,
    .stInfo p, .stWarning p, .stError p, .stSuccess p {
        color: #E2E8F0 !important;
    }
    [data-testid="stAlert"][data-baseweb="notification"] {
        background-color: #1E293B !important;
        border-color: #334155 !important;
    }
    /* ── Segmented control / radio group ── */
    [data-testid="stSegmentedControl"] label p,
    [data-testid="stSegmentedControl"] span {
        color: #CBD5E1 !important;
    }
    /* ── Sidebar nav links ── */
    [data-testid="stSidebarNavLink"] span,
    [data-testid="stSidebarNavLink"] p {
        color: #CBD5E1 !important;
    }
    [data-testid="stSidebarNavLink"][aria-selected="true"] span,
    [data-testid="stSidebarNavLink"][aria-selected="true"] p {
        color: #F8FAFC !important;
    }
    /* ── Card borders ── */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #111827 !important;
        border: 1px solid #1E293B !important;
        border-radius: 10px !important;
        padding: 4px !important;
        transition: border-color 0.2s ease;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: #334155 !important;
    }
    /* ── Inputs ── */
    .stTextInput input, .stTextArea textarea,
    .stSelectbox div[data-baseweb="select"] {
        background-color: #111827 !important;
        color: #F8FAFC !important;
        border: 1px solid #1E293B !important;
        border-radius: 8px !important;
        font-size: 0.9rem !important;
    }
    .stTextInput input::placeholder, .stTextArea textarea::placeholder {
        color: #475569 !important;
    }
    .stTextInput input:focus, .stTextArea textarea:focus {
        border-color: #3B82F6 !important;
        box-shadow: 0 0 0 1px #3B82F6 !important;
    }
    /* ── Tabs ── */
    [data-baseweb="tab"] {
        color: #94A3B8 !important;
        font-size: 0.9rem !important;
        font-weight: 500 !important;
        border-bottom-width: 2px !important;
    }
    [data-baseweb="tab"][aria-selected="true"] {
        color: #3B82F6 !important;
        border-bottom-color: #3B82F6 !important;
    }
    [data-baseweb="tab"] p, [data-baseweb="tab"] span {
        color: inherit !important;
    }
    /* ── Code pills (tags) ── */
    code {
        background-color: #1E293B !important;
        color: #93C5FD !important;
        border: 1px solid #334155 !important;
        border-radius: 9999px !important;
        padding: 2px 10px !important;
        font-size: 0.8rem !important;
        font-weight: 500 !important;
    }
    /* ── Expander ── */
    [data-testid="stExpander"] {
        background-color: #111827 !important;
        border: 1px solid #1E293B !important;
        border-radius: 8px !important;
    }
    [data-testid="stExpander"] summary * {
        color: #E2E8F0 !important;
        font-weight: 500 !important;
    }
    /* ── Divider ── */
    hr {
        border-color: #1E293B !important;
    }
    /* ════════════════════════════════════════
       BUTTON ANIMATIONS (dark theme)
       ════════════════════════════════════════ */
    .stButton button {
        border-radius: 8px !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        padding: 0.45rem 1rem !important;
        transition: transform 0.18s cubic-bezier(0.4,0,0.2,1),
                    box-shadow 0.18s cubic-bezier(0.4,0,0.2,1),
                    background-color 0.18s ease,
                    border-color 0.18s ease !important;
        transform: translateY(0) !important;
    }
    .stButton button[kind="primary"] {
        background-color: #2563EB !important;
        border: 1px solid #3B82F6 !important;
        color: #FFFFFF !important;
    }
    .stButton button[kind="primary"]:hover {
        background-color: #1D4ED8 !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(37, 99, 235, 0.45) !important;
    }
    .stButton button[kind="primary"]:active {
        transform: translateY(0) scale(0.97) !important;
        box-shadow: none !important;
        transition-duration: 0.08s !important;
    }
    .stButton button[kind="secondary"] {
        background-color: #1E293B !important;
        border: 1px solid #334155 !important;
        color: #E2E8F0 !important;
    }
    .stButton button[kind="secondary"]:hover {
        background-color: #263348 !important;
        border-color: #475569 !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35) !important;
    }
    .stButton button[kind="secondary"]:active {
        transform: translateY(0) scale(0.97) !important;
        box-shadow: none !important;
        transition-duration: 0.08s !important;
    }
    /* Disabled state stays flat */
    .stButton button:disabled {
        transform: none !important;
        box-shadow: none !important;
        opacity: 0.4 !important;
    }
    /* ── Link Buttons (Steam, IMDb, Spotify) ── */
    .stLinkButton a {
        border-radius: 8px !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        padding: 0.45rem 1rem !important;
        background-color: #1E293B !important;
        border: 1px solid #334155 !important;
        color: #E2E8F0 !important;
        text-decoration: none !important;
        transition: transform 0.18s cubic-bezier(0.16, 1, 0.3, 1),
                    box-shadow 0.18s cubic-bezier(0.16, 1, 0.3, 1),
                    background-color 0.18s ease,
                    border-color 0.18s ease !important;
        transform: translateY(0) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
    }
    .stLinkButton a:hover {
        background-color: #263348 !important;
        border-color: #475569 !important;
        color: #FFFFFF !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35) !important;
    }
    .stLinkButton a:active {
        transform: translateY(0) scale(0.97) !important;
        box-shadow: none !important;
    }
    /* ── Accessibility & Performance ── */
    button:focus-visible, input:focus-visible, textarea:focus-visible, a:focus-visible {
        outline: 2px solid #3B82F6 !important;
        outline-offset: 2px !important;
    }
    @media (prefers-reduced-motion: reduce) {
        *, ::before, ::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
            scroll-behavior: auto !important;
            transform: none !important;
        }
    }
    </style>
    """
else:
    # Modern Minimal Light Palette
    custom_css = """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
        letter-spacing: -0.011em !important;
    }
    .stApp {
        background-color: #FAFAFC !important;
        color: #0F172A !important;
    }
    header, [data-testid="stHeader"] {
        background-color: #FAFAFC !important;
    }
    [data-testid="stSidebar"] {
        background-color: #FFFFFF !important;
        border-right: 1px solid #E5E7EB !important;
    }
    h1, h2, h3, h4, h5, h6 {
        color: #0F172A !important;
        font-weight: 600 !important;
        letter-spacing: -0.025em !important;
        text-wrap: balance !important;
    }
    p, span, label, [data-testid="stWidgetLabel"] *,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li {
        color: #334155 !important;
        text-wrap: pretty !important;
    }
    /* ── Tabular numbers for metrics, stats, years, match percentages ── */
    [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"],
    code,
    span:has(> b),
    div[style*="font-weight:700"],
    div[style*="font-weight: 700"],
    div[style*="font-weight:800"],
    div[style*="font-weight: 800"] {
        font-variant-numeric: tabular-nums !important;
        font-feature-settings: "tnum" 1 !important;
    }
    small, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {
        color: #64748B !important;
        font-size: 0.85rem !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E5E7EB !important;
        border-radius: 10px !important;
        padding: 4px !important;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03) !important;
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: #CBD5E1 !important;
        box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05) !important;
    }
    .stTextInput input, .stTextArea textarea,
    .stSelectbox div[data-baseweb="select"] {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 8px !important;
        font-size: 0.9rem !important;
    }
    .stTextInput input:focus, .stTextArea textarea:focus {
        border-color: #2563EB !important;
        box-shadow: 0 0 0 1px #2563EB !important;
    }
    [data-baseweb="tab"] {
        color: #64748B !important;
        font-size: 0.9rem !important;
        font-weight: 500 !important;
        border-bottom-width: 2px !important;
    }
    [data-baseweb="tab"][aria-selected="true"] {
        color: #2563EB !important;
        border-bottom-color: #2563EB !important;
    }
    code {
        background-color: #EFF6FF !important;
        color: #1D4ED8 !important;
        border: 1px solid #DBEAFE !important;
        border-radius: 9999px !important;
        padding: 2px 10px !important;
        font-size: 0.8rem !important;
        font-weight: 500 !important;
    }
    [data-testid="stExpander"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E5E7EB !important;
        border-radius: 8px !important;
    }
    [data-testid="stExpander"] summary * {
        color: #0F172A !important;
        font-weight: 500 !important;
    }
    /* ════════════════════════════════════════
       BUTTON ANIMATIONS (light theme)
       ════════════════════════════════════════ */
    .stButton button {
        border-radius: 8px !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        padding: 0.45rem 1rem !important;
        transition: transform 0.18s cubic-bezier(0.4,0,0.2,1),
                    box-shadow 0.18s cubic-bezier(0.4,0,0.2,1),
                    background-color 0.18s ease,
                    border-color 0.18s ease !important;
        transform: translateY(0) !important;
    }
    .stButton button[kind="primary"] {
        background-color: #2563EB !important;
        border: 1px solid #2563EB !important;
        color: #FFFFFF !important;
    }
    .stButton button[kind="primary"]:hover {
        background-color: #1D4ED8 !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(37, 99, 235, 0.35) !important;
    }
    .stButton button[kind="primary"]:active {
        transform: translateY(0) scale(0.97) !important;
        box-shadow: none !important;
        transition-duration: 0.08s !important;
    }
    .stButton button[kind="secondary"] {
        background-color: #F8FAFC !important;
        border: 1px solid #E2E8F0 !important;
        color: #334155 !important;
    }
    .stButton button[kind="secondary"]:hover {
        background-color: #F1F5F9 !important;
        border-color: #CBD5E1 !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08) !important;
    }
    .stButton button[kind="secondary"]:active {
        transform: translateY(0) scale(0.97) !important;
        box-shadow: none !important;
        transition-duration: 0.08s !important;
    }
    /* Disabled state stays flat */
    .stButton button:disabled {
        transform: none !important;
        box-shadow: none !important;
        opacity: 0.45 !important;
    }
    /* ── Link Buttons (Steam, IMDb, Spotify) ── */
    .stLinkButton a {
        border-radius: 8px !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        padding: 0.45rem 1rem !important;
        background-color: #F8FAFC !important;
        border: 1px solid #E2E8F0 !important;
        color: #334155 !important;
        text-decoration: none !important;
        transition: transform 0.18s cubic-bezier(0.16, 1, 0.3, 1),
                    box-shadow 0.18s cubic-bezier(0.16, 1, 0.3, 1),
                    background-color 0.18s ease,
                    border-color 0.18s ease !important;
        transform: translateY(0) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
    }
    .stLinkButton a:hover {
        background-color: #F1F5F9 !important;
        border-color: #CBD5E1 !important;
        color: #0F172A !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08) !important;
    }
    .stLinkButton a:active {
        transform: translateY(0) scale(0.97) !important;
        box-shadow: none !important;
    }
    /* ── Accessibility & Performance ── */
    button:focus-visible, input:focus-visible, textarea:focus-visible, a:focus-visible {
        outline: 2px solid #2563EB !important;
        outline-offset: 2px !important;
    }
    @media (prefers-reduced-motion: reduce) {
        *, ::before, ::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
            scroll-behavior: auto !important;
            transform: none !important;
        }
    }
    </style>
    """

st.markdown(custom_css, unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# Determine navigation based on login session state
# -----------------------------------------------------------------------------
if "user_id" not in st.session_state:
    login_page = st.Page("views/login.py", title="Sign In", icon=":material/login:", default=True)
    pg = st.navigation([login_page])
else:
    show_welcome = st.session_state.get("show_welcome", False)
    
    reco_page = st.Page("views/recommendations.py", title="Recommendations", icon=":material/auto_awesome:", default=not show_welcome)
    profile_page = st.Page("views/profile.py", title="My Profile", icon=":material/account_circle:")
    settings_page = st.Page("views/settings.py", title="Settings", icon=":material/settings:")
    
    if show_welcome:
        welcome_page = st.Page("views/welcome.py", title="Get Started", icon=":material/explore:", default=True)
        pages = [welcome_page, reco_page, profile_page, settings_page]
    else:
        pages = [reco_page, profile_page, settings_page]

    pg = st.navigation(pages)

pg.run()
