"""Smoke tests for the Streamlit UI using AppTest."""
from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_app_login_gate():
    """Verify that an unauthenticated user only sees the login gate."""
    app_path = Path(__file__).parent.parent / "app" / "main.py"
    at = AppTest.from_file(str(app_path), default_timeout=15)
    at.run()
    
    assert not at.exception
    # Should display Sign In page by default
    assert "Sign In" in at.title[0].value or "PRISM" in at.title[0].value


def test_app_authenticated_session():
    """Verify that setting user_id renders the main recommendation page without error."""
    app_path = Path(__file__).parent.parent / "app" / "main.py"
    at = AppTest.from_file(str(app_path), default_timeout=15)
    
    # Simulate active login session
    at.session_state["user_id"] = 1
    at.session_state["username"] = "demo_tester"
    at.run()
    assert not at.exception

    # Simulate new user with welcome screen
    at_welcome = AppTest.from_file(str(app_path), default_timeout=15)
    at_welcome.session_state["user_id"] = 2
    at_welcome.session_state["username"] = "newbie"
    at_welcome.session_state["show_welcome"] = True
    at_welcome.run()
    assert not at_welcome.exception
