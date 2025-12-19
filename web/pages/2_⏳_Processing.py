"""
Processing Queue Page

Shows videos currently being generated with real-time progress updates.
"""
import logging
import sys
import time
from pathlib import Path
import streamlit as st

# Add web directory to path for imports
WEB_ROOT = Path(__file__).parent.parent
if str(WEB_ROOT) not in sys.path:
    sys.path.insert(0, str(WEB_ROOT))

from components.auth import require_auth
from services.supabase_client import get_supabase

logger = logging.getLogger(__name__)

user = require_auth()

st.title("⏳ Processing Queue")

# Fetch processing videos
supabase = get_supabase()

try:
    result = supabase.table("videos")\
        .select("*")\
        .eq("user_id", user.id)\
        .eq("status", "processing")\
        .order("created_at", desc=True)\
        .execute()
    
    videos = result.data
except Exception as e:
    logger.error(f"Failed to fetch processing videos: {e}")
    st.error("Failed to load processing queue. Please refresh.")
    videos = []

if not videos:
    st.info("🎉 No videos are currently processing.")
    st.markdown("**Ready to create something?**")
    if st.button("🎬 Generate New Video", type="primary"):
        st.switch_page("pages/1_🎬_Generate.py")
else:
    st.markdown(f"**{len(videos)}** video(s) in progress")
    
    for video in videos:
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.markdown(f"### {video['title']}")
                
                # Format timestamp
                created = video['created_at'][:16].replace('T', ' ')
                st.caption(f"Started: {created}")
                
                # Progress bar
                progress = video.get("progress", 0)
                phase = video.get("current_phase", "Initializing")
                
                st.progress(progress / 100, text=f"{phase} ({progress}%)")
                
            with col2:
                # Estimated time remaining
                if progress > 0 and progress < 100:
                    params = video.get("input_params", {})
                    duration_min = params.get("duration", 3)
                    # Rough estimate: 2 min processing per 1 min video
                    total_estimate = duration_min * 2
                    elapsed_ratio = progress / 100
                    if elapsed_ratio > 0:
                        remaining = total_estimate * (1 - elapsed_ratio)
                        st.metric("Est. Remaining", f"{remaining:.0f} min")
                elif progress == 0:
                    st.metric("Status", "Queued")
    
    # Auto-refresh info
    st.caption("🔄 This page auto-refreshes every 5 seconds")
    
    # Auto-refresh every 5 seconds
    time.sleep(5)
    st.rerun()
