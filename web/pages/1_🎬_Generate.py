"""
Video Generation Page

Allows users to configure and start video generation.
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
from services.credits_service import get_user_credits
from utils.config import LONG_VIDEO_WARNING_MINUTES

logger = logging.getLogger(__name__)

# Require authentication
user = require_auth()

st.title("Generate Video")

# Check credits
credits = get_user_credits(user.id)
if credits <= 0:
    st.error("No credits remaining. Please contact support for refill.")
    st.stop()

st.success(f"You have **{credits}** credits remaining. Each video costs **1 credit**.")

# Generation Form
with st.form("generation_form"):
    st.subheader("Video Settings")
    
    # Topic is ALWAYS required
    topic = st.text_area(
        "Topic / Description *",
        placeholder="Enter your video topic (e.g., '10 surprising facts about space')",
        help="Required. Minimum 10 characters. Be descriptive for better results.",
        max_chars=500
    )
    
    # URL is optional additional input
    source_url = st.text_input(
        "YouTube URL (Optional)",
        placeholder="https://www.youtube.com/watch?v=...",
        help="Optional. We'll extract the transcript as reference for the script."
    )
    
    st.divider()
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Duration slider (1-60 minutes)
        duration = st.slider(
            "Duration (minutes)",
            min_value=1,
            max_value=60,
            value=3,
            help="Target video length. Longer videos take more time to generate."
        )
        
        # Visual source
        visual_source = st.selectbox(
            "Visual Source",
            options=["ai_images", "stock_video"],
            format_func=lambda x: "AI Generated Images" if x == "ai_images" else "Stock Video",
            help="AI images are unique but slower. Stock video is faster."
        )
    
    with col2:
        # Language
        language = st.selectbox(
            "Language",
            options=["en", "es", "pt"],
            format_func=lambda x: {"en": "English", "es": "Spanish", "pt": "Portuguese"}[x]
        )
        
        # Audio provider
        audio_provider = st.selectbox(
            "Voice Provider",
            options=["gemini", "elevenlabs"],
            format_func=lambda x: {"gemini": "Google Gemini", "elevenlabs": "ElevenLabs"}[x]
        )
    
    st.divider()
    
    # AI Images specific options
    if visual_source == "ai_images":
        st.subheader("AI Image Options")
        ai_col1, ai_col2 = st.columns(2)
        
        with ai_col1:
            # Visual style for script prompts (NOT video preset)
            visual_style = st.selectbox(
                "Visual Style",
                options=[
                    "cinematic realism",
                    "3D animation style",
                    "photorealistic",
                    "minimalist illustration",
                    "artistic concept art",
                    "documentary style"
                ],
                help="Style used for AI image prompts. Different from video editing preset."
            )
            
        with ai_col2:
            # Image provider
            image_provider = st.selectbox(
                "Image Provider",
                options=["google", "openai"],
                format_func=lambda x: {"google": "Google Imagen", "openai": "OpenAI DALL-E"}[x],
                help="AI service to generate images."
            )
        
        # Total images slider
        default_images = max(5, min(30, duration * 4))  # ~4 images per minute
        total_images = st.slider(
            "Total Images",
            min_value=5,
            max_value=30,
            value=int(default_images),
            help="Number of images to generate. More images = more variety but longer generation time."
        )
        
        st.divider()
    else:
        # Defaults for stock video mode
        visual_style = None
        image_provider = None
        total_images = None
    
    # Advanced Options
    with st.expander("Advanced Options"):
        video_preset = st.selectbox(
            "Video Editing Preset",
            options=["cinematic"],
            format_func=lambda x: x.title(),
            help="Effects, transitions, and subtitle styles for video editing."
        )
        
        instructions = st.text_input(
            "Target Audience / Instructions",
            placeholder="e.g., 'Young adults interested in technology'",
            help="Optional instructions for script generation"
        )
    
    # Submit - shows 1 credit cost
    submitted = st.form_submit_button(
        "Generate Video (1 Credit)",
        use_container_width=True,
        type="primary"
    )

# Duration warning (outside form to show dynamically)
if duration > LONG_VIDEO_WARNING_MINUTES:
    st.warning(
        f"Videos longer than {LONG_VIDEO_WARNING_MINUTES} minutes may take significantly longer "
        f"to generate (up to 30 minutes). Consider starting with a shorter video."
    )

# Handle submission
if submitted:
    # Validation - topic is ALWAYS required
    if not topic or len(topic.strip()) < 10:
        st.error("Topic must be at least 10 characters")
        st.stop()
    
    # Validate URL format if provided
    if source_url and not source_url.strip().startswith("http"):
        st.error("Please enter a valid URL starting with http:// or https://")
        st.stop()
    
    # Import here to avoid circular imports
    from services.video_service import start_video_generation
    
    # Start generation
    with st.spinner("Starting video generation..."):
        try:
            video_id = start_video_generation(
                user_id=user.id,
                title=topic[:50] if topic else "Untitled",
                topic=topic.strip(),
                source_url=source_url.strip() if source_url else None,
                duration=float(duration),
                visual_source=visual_source,
                language=language,
                audio_provider=audio_provider,
                video_preset=video_preset,
                visual_style=visual_style,
                image_provider=image_provider,
                total_images=total_images,
                instructions=instructions.strip() if instructions else None
            )
            
            logger.info(f"Started video generation {video_id} for user {user.id}")
            st.success("Video generation started!")
            st.balloons()
            
            # Redirect to processing page
            st.switch_page("pages/2_⏳_Processing.py")
            
        except Exception as e:
            logger.error(f"Failed to start video generation: {e}")
            st.error(f"Failed to start generation: {str(e)}")
