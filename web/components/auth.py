"""
Authentication components for Streamlit web GUI.
Handles login, signup, logout, and session management with Supabase Auth.
"""
import logging
import streamlit as st
from services.supabase_client import get_supabase

logger = logging.getLogger(__name__)


def init_session_state():
    """Initialize authentication session state variables."""
    if "user" not in st.session_state:
        st.session_state.user = None
    if "access_token" not in st.session_state:
        st.session_state.access_token = None


def login_form():
    """Display login form and handle authentication."""
    st.subheader("🔐 Login")
    
    with st.form("login_form"):
        email = st.text_input("Email", placeholder="you@example.com")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login", use_container_width=True)
        
        if submitted:
            if not email or not password:
                st.error("Please enter both email and password")
                return
                
            try:
                supabase = get_supabase()
                response = supabase.auth.sign_in_with_password({
                    "email": email,
                    "password": password
                })
                st.session_state.user = response.user
                st.session_state.access_token = response.session.access_token
                logger.info(f"User logged in: {email}")
                st.success("Logged in successfully!")
                st.rerun()
            except Exception as e:
                logger.warning(f"Login failed for {email}: {e}")
                st.error(f"Login failed: {str(e)}")


def signup_form():
    """Display signup form and create new user."""
    st.subheader("✨ Create Account")
    
    with st.form("signup_form"):
        email = st.text_input("Email", placeholder="you@example.com")
        password = st.text_input("Password", type="password")
        confirm = st.text_input("Confirm Password", type="password")
        submitted = st.form_submit_button("Sign Up", use_container_width=True)
        
        if submitted:
            if not email or not password:
                st.error("Please fill in all fields")
                return
            if password != confirm:
                st.error("Passwords do not match")
                return
            if len(password) < 6:
                st.error("Password must be at least 6 characters")
                return
                
            try:
                supabase = get_supabase()
                response = supabase.auth.sign_up({
                    "email": email,
                    "password": password
                })
                logger.info(f"New user signed up: {email}")
                st.success("Account created! Please check your email to verify, then login.")
            except Exception as e:
                logger.warning(f"Signup failed for {email}: {e}")
                st.error(f"Signup failed: {str(e)}")


def logout():
    """Log out current user and clear session."""
    try:
        supabase = get_supabase()
        supabase.auth.sign_out()
        logger.info(f"User logged out: {st.session_state.user.email if st.session_state.user else 'unknown'}")
    except Exception as e:
        logger.warning(f"Logout error (continuing anyway): {e}")
    
    st.session_state.user = None
    st.session_state.access_token = None
    st.rerun()


def require_auth():
    """
    Guard function to require authentication.
    Displays login/signup forms if not authenticated.
    
    Returns:
        User object if authenticated, stops execution otherwise
    """
    init_session_state()
    
    if st.session_state.user is None:
        st.warning("Please log in to continue.")
        tab1, tab2 = st.tabs(["Login", "Sign Up"])
        with tab1:
            login_form()
        with tab2:
            signup_form()
        st.stop()
    
    return st.session_state.user


def get_current_user_id() -> str:
    """
    Get current authenticated user's UUID.
    
    Returns:
        User UUID string or None if not authenticated
    """
    if st.session_state.user:
        return st.session_state.user.id
    return None
