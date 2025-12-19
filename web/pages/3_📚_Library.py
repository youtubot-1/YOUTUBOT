"""
Video Library Page

Displays completed and failed videos with playback and download options.
"""
import logging
import sys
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

st.title("📚 Video Library")

# Fetch completed/failed videos
supabase = get_supabase()

try:
    result = supabase.table("videos")\
        .select("*")\
        .eq("user_id", user.id)\
        .in_("status", ["completed", "failed"])\
        .order("created_at", desc=True)\
        .execute()
    
    videos = result.data
except Exception as e:
    logger.error(f"Failed to fetch video library: {e}")
    st.error("Failed to load video library. Please refresh.")
    videos = []

if not videos:
    st.info("📭 No videos yet. Generate your first video!")
    if st.button("🎬 Generate Video", type="primary"):
        st.switch_page("pages/1_🎬_Generate.py")
else:
    # Stats
    completed_count = len([v for v in videos if v["status"] == "completed"])
    failed_count = len([v for v in videos if v["status"] == "failed"])
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Videos", len(videos))
    with col2:
        st.metric("Completed", completed_count)
    with col3:
        st.metric("Failed", failed_count)
    
    st.divider()
    
    # Filter tabs
    tab1, tab2, tab3 = st.tabs(["All", "✅ Completed", "❌ Failed"])
    
    def display_videos(video_list):
        if not video_list:
            st.info("No videos in this category")
            return
        
        # Grid layout (3 columns)
        cols = st.columns(3)
        for idx, video in enumerate(video_list):
            with cols[idx % 3]:
                with st.container(border=True):
                    # Title
                    title = video['title'][:40]
                    if len(video['title']) > 40:
                        title += "..."
                    st.markdown(f"**{title}**")
                    
                    if video["status"] == "completed" and video.get("video_url"):
                        # Video player
                        try:
                            st.video(video["video_url"])
                        except Exception as e:
                            logger.warning(f"Failed to load video player: {e}")
                            st.warning("Video preview unavailable")
                        
                        # Download button
                        st.link_button(
                            "⬇️ Download",
                            video["video_url"],
                            use_container_width=True
                        )
                    else:
                        # Failed video
                        error_msg = video.get('error_message', 'Unknown error')
                        if len(error_msg) > 100:
                            error_msg = error_msg[:100] + "..."
                        st.error(f"Failed: {error_msg}")
                    
                    # Metadata
                    created_date = video["created_at"][:10]
                    params = video.get("input_params", {})
                    duration = params.get("duration", "?")
                    st.caption(f"📅 {created_date} • ⏱️ {duration} min")
    
    with tab1:
        display_videos(videos)
    
    with tab2:
        completed = [v for v in videos if v["status"] == "completed"]
        display_videos(completed)
    
    with tab3:
        failed = [v for v in videos if v["status"] == "failed"]
        display_videos(failed)
