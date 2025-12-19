"""
YOUTUBOT Web GUI - Main Application Entry Point

A Streamlit-based web interface for the YOUTUBOT video generation bot.
Provides authentication, video generation, and library management.
"""
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

import streamlit as st

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Configure logging before other imports
def setup_logging():
    """Configure application logging with file rotation."""
    log_dir = Path(__file__).parent / "logs"
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / "youtubot_web.log"
    
    # Create formatters and handlers
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # File handler with rotation (5MB max, keep 3 backups)
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5*1024*1024,
        backupCount=3,
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.WARNING)
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    return logging.getLogger(__name__)

logger = setup_logging()

# Now import app components (after path is set)
from components.auth import init_session_state, require_auth, logout
from services.credits_service import get_user_credits

# Page configuration
st.set_page_config(
    page_title="YOUTUBOT",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session
init_session_state()

# Sidebar
with st.sidebar:
    st.title("🎬 YOUTUBOT")
    st.caption("AI-Powered Video Generation")
    
    if st.session_state.user:
        st.divider()
        
        # Credits display
        credits = get_user_credits(st.session_state.user.id)
        if credits > 5:
            credit_color = "green"
        elif credits > 2:
            credit_color = "orange"
        else:
            credit_color = "red"
        
        st.markdown(f"**Credits:** :{credit_color}[{credits}/10]")
        st.caption("1 credit = 1 video")
        
        st.divider()
        
        # User info
        st.text(f"📧 {st.session_state.user.email}")
        if st.button("Logout", use_container_width=True):
            logout()

# Main content
if st.session_state.user is None:
    st.title("Welcome to YOUTUBOT")
    st.markdown("""
    Generate professional YouTube videos automatically using AI.
    
    ### ✨ Features
    - 🎯 **Topic-based generation** - Just describe your video idea
    - 🔗 **URL-based generation** - Rewrite content from YouTube videos
    - 🎨 **AI-generated visuals** - Unique images created by AI
    - 🎬 **Stock video mode** - Professional stock footage
    - 🎙️ **AI voiceover** - Natural-sounding narration
    - 📝 **Auto subtitles** - Automatically generated captions
    
    ### 💳 Pricing
    - **10 credits** on signup
    - **1 credit** per video (any configuration)
    """)
    
    require_auth()
else:
    st.title("🎬 Dashboard")
    
    # Quick stats
    col1, col2, col3 = st.columns(3)
    
    with col1:
        credits = get_user_credits(st.session_state.user.id)
        st.metric("Available Credits", f"{credits}/10")
    
    with col2:
        st.metric("Videos Generated", "—")  # TODO: Count from DB
    
    with col3:
        st.metric("This Month", "—")  # TODO: Count from DB
    
    st.divider()
    
    st.info("👈 Use the sidebar to navigate between **Generate**, **Processing**, and **Library** pages.")
    
    # Quick actions
    st.subheader("Quick Actions")
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🎬 Generate New Video", use_container_width=True, type="primary"):
            st.switch_page("pages/1_🎬_Generate.py")
    
    with col2:
        if st.button("📚 View Library", use_container_width=True):
            st.switch_page("pages/3_📚_Library.py")

logger.info("App loaded successfully")
