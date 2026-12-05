"""Smoke tests for the Streamlit UI using AppTest."""
from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_app_login_gate():
    """Verify that an unauthenticated user only sees the login gate and cannot spoof ?u=admin."""
    app_path = Path(__file__).parent.parent / "app" / "main.py"
    at = AppTest.from_file(str(app_path), default_timeout=60)
    at.query_params["u"] = "admin"
    at.query_params["s"] = "admin.9999999999.forgedsignature"
    at.run()
    
    assert not at.exception, [e.message for e in at.exception]
    assert "user_id" not in at.session_state
    # Should display Sign In page by default
    assert "Sign In" in at.title[0].value or "PRISM" in at.title[0].value


def test_app_authenticated_session():
    """Verify that setting user_id renders the main recommendation page without error."""
    app_path = Path(__file__).parent.parent / "app" / "main.py"
    at = AppTest.from_file(str(app_path), default_timeout=60)
    
    # Simulate active login session
    at.session_state["user_id"] = 1
    at.session_state["username"] = "demo_tester"
    at.run()
    assert not at.exception, [e.message for e in at.exception]

    # Simulate new user with welcome screen
    at_welcome = AppTest.from_file(str(app_path), default_timeout=60)
    at_welcome.session_state["user_id"] = 2
    at_welcome.session_state["username"] = "newbie"
    at_welcome.session_state["show_welcome"] = True
    at_welcome.run()
    assert not at_welcome.exception, [e.message for e in at_welcome.exception]

    # Simulate authenticated user switching to SVD Collaborative Filtering mode
    at_svd = AppTest.from_file(str(app_path), default_timeout=60)
    at_svd.session_state["user_id"] = 2
    at_svd.session_state["username"] = "alex_scifi"
    at_svd.session_state["reco_engine_mode"] = "svd"
    at_svd.run()
    assert not at_svd.exception, [e.message for e in at_svd.exception]
