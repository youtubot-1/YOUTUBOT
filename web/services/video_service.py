"""
Video generation service.

Handles starting video generation jobs in background threads,
tracking progress, and managing job lifecycle with timeout handling.
"""
import threading
import asyncio
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from services.supabase_client import get_supabase
from services.storage_service import upload_video_to_storage
from services.credits_service import deduct_credit
from utils.config import VIDEO_GENERATION_TIMEOUT_MINUTES, PROJECT_ROOT

logger = logging.getLogger(__name__)

# Track active generation threads for timeout monitoring
_active_jobs = {}


def update_video_progress(video_id: str, progress: int, phase: str):
    """Update video progress in database."""
    try:
        supabase = get_supabase()
        supabase.table("videos").update({
            "progress": min(progress, 100),
            "current_phase": phase
        }).eq("id", video_id).execute()
    except Exception as e:
        logger.error(f"Failed to update progress for {video_id}: {e}")


def mark_video_completed(video_id: str, video_url: str, user_id: str):
    """Mark video as completed and deduct credit."""
    try:
        supabase = get_supabase()
        supabase.table("videos").update({
            "status": "completed",
            "progress": 100,
            "current_phase": "Completed",
            "video_url": video_url,
            "completed_at": datetime.utcnow().isoformat()
        }).eq("id", video_id).execute()
        
        # Deduct 1 credit on successful completion
        if deduct_credit(user_id):
            logger.info(f"Deducted 1 credit for video {video_id}")
        else:
            logger.warning(f"Failed to deduct credit for video {video_id}")
        
        # Remove from active jobs
        _active_jobs.pop(video_id, None)
        
    except Exception as e:
        logger.error(f"Failed to mark video {video_id} as completed: {e}")


def mark_video_failed(video_id: str, error_message: str):
    """Mark video as failed (no credit deduction)."""
    try:
        supabase = get_supabase()
        supabase.table("videos").update({
            "status": "failed",
            "current_phase": "Failed",
            "error_message": error_message[:500]  # Truncate long errors
        }).eq("id", video_id).execute()
        
        # Remove from active jobs
        _active_jobs.pop(video_id, None)
        
        logger.info(f"Marked video {video_id} as failed: {error_message[:100]}")
        
    except Exception as e:
        logger.error(f"Failed to mark video {video_id} as failed: {e}")


def _run_generation_async(
    video_id: str,
    user_id: str,
    config_dict: dict
):
    """
    Run video generation in background thread with new event loop.
    
    This function runs in a separate thread and creates its own asyncio
    event loop to execute the async production workflow.
    """
    start_time = datetime.utcnow()
    timeout_delta = timedelta(minutes=VIDEO_GENERATION_TIMEOUT_MINUTES)
    
    async def _generate():
        # Ensure project root is in path for bot imports
        if str(PROJECT_ROOT) not in sys.path:
            sys.path.insert(0, str(PROJECT_ROOT))
        
        from src.workflows.production import run_production_workflow
        from src.config.config_manager import ProductionConfig
        from src.audio.music import get_background_music
        import shutil
        
        # Create video-specific output directory for web generations
        output_dir = PROJECT_ROOT / "projects" / "web_generations" / video_id
        output_dir.mkdir(parents=True, exist_ok=True)
        output_dir_str = str(output_dir)
        
        # Build config from dict
        video_preset = config_dict.get("video_preset") or "cinematic"
        visual_style = config_dict.get("visual_style") or "cinematic realism"
        enable_music = True
        
        try:
            music_path = get_background_music(mood=video_preset)
        except Exception as e:
            logger.warning(f"Failed to get background music: {e}")
            music_path = None
        
        # Get image provider from config or determine from visual source
        if config_dict["visual_source"] == "ai_images":
            image_provider = config_dict.get("image_provider") or "google"
        else:
            image_provider = "pixabay"
        
        config = ProductionConfig(
            topic=config_dict["topic"],
            duration=config_dict["duration"],
            style=visual_style,  # Visual style for script generation
            visual_source=config_dict["visual_source"],
            language=config_dict["language"],
            script_provider="google",
            audio_provider=config_dict["audio_provider"],
            image_provider=image_provider,
            source_url=config_dict.get("source_url"),
            instructions=config_dict.get("instructions"),
            total_images=config_dict.get("total_images"),
            enable_music=enable_music,
            music_path=music_path,
            enable_effects=True,
            effect_filter=None,
            subtitle_style="default",
            skip_video=False,
            visual_model=None,
            voice=config_dict.get("voice_id"),  # Pass voice_id to config
            video_preset=video_preset,
            output_file=None,
            overlays=None,
            output_dir=output_dir_str  # Pass video-specific directory
        )
        
        # Progress callback that updates DB and checks timeout
        def on_progress(progress: int, phase: str):
            # Check timeout
            elapsed = datetime.utcnow() - start_time
            if elapsed > timeout_delta:
                raise TimeoutError(
                    f"Video generation exceeded {VIDEO_GENERATION_TIMEOUT_MINUTES} minute timeout"
                )
            update_video_progress(video_id, progress, phase)
        
        try:
            logger.info(f"Starting production workflow for video {video_id}")
            logger.info(f"Output directory: {output_dir_str}")
            
            # Run the production workflow with progress callback
            output_path = await run_production_workflow(config, on_progress=on_progress)
            
            # Upload to Supabase Storage
            update_video_progress(video_id, 98, "Uploading to cloud")
            video_url = upload_video_to_storage(output_path, user_id, video_id)
            
            # Mark complete and deduct credit
            mark_video_completed(video_id, video_url, user_id)
            logger.info(f"Video {video_id} completed successfully")
            
            # Cleanup: Delete local project folder after successful upload
            try:
                if output_dir.exists():
                    shutil.rmtree(output_dir)
                    logger.info(f"Cleaned up local files: {output_dir}")
            except Exception as cleanup_error:
                logger.warning(f"Failed to cleanup {output_dir}: {cleanup_error}")
            
        except TimeoutError as e:
            logger.error(f"Video {video_id} timed out: {e}")
            mark_video_failed(video_id, str(e))
            
        except Exception as e:
            logger.exception(f"Video generation failed for {video_id}")
            mark_video_failed(video_id, str(e))
    
    # Run in new event loop (required for threading)
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(_generate())
    except Exception as e:
        logger.exception(f"Event loop error for video {video_id}")
        mark_video_failed(video_id, f"Internal error: {str(e)}")
    finally:
        loop.close()


def start_video_generation(
    user_id: str,
    title: str,
    topic: str,
    duration: float,
    visual_source: str,
    language: str,
    voice_id: Optional[str] = None,
    audio_provider: Optional[str] = None,
    source_url: Optional[str] = None,
    video_preset: Optional[str] = None,
    visual_style: Optional[str] = None,
    image_provider: Optional[str] = None,
    total_images: Optional[int] = None,
    instructions: Optional[str] = None
) -> str:
    """
    Start video generation in background and return video ID.
    
    Args:
        user_id: User's UUID
        title: Video title
        topic: Video topic/description (always required)
        duration: Target duration in minutes
        visual_source: "ai_images" or "stock_video"
        language: Language code (en, es, pt)
        audio_provider: "gemini" or "elevenlabs"
        source_url: Optional YouTube URL for transcript reference
        video_preset: Optional video editing preset name
        visual_style: Optional visual style for AI image prompts
        image_provider: Optional image provider ("google" or "openai")
        total_images: Optional number of images to generate
        instructions: Optional target audience instructions
        
    Returns:
        UUID of created video record
    """
    supabase = get_supabase()
    
    # Create video record in database
    result = supabase.table("videos").insert({
        "user_id": user_id,
        "title": title[:100],
        "status": "processing",
        "progress": 0,
        "current_phase": "Queued",
        "duration_minutes": int(duration),
        "input_params": {
            "topic": topic,
            "source_url": source_url,
            "duration": duration,
            "visual_source": visual_source,
            "language": language,
            "voice_id": voice_id,
            "audio_provider": audio_provider,
            "video_preset": video_preset,
            "visual_style": visual_style,
            "image_provider": image_provider,
            "total_images": total_images,
            "instructions": instructions
        }
    }).execute()
    
    video_id = result.data[0]["id"]
    logger.info(f"Created video record {video_id} for user {user_id}")
    
    # Config for worker thread
    config_dict = {
        "topic": topic,
        "duration": duration,
        "visual_source": visual_source,
        "language": language,
        "voice_id": voice_id,  # New voice_id parameter
        "audio_provider": audio_provider or "gemini",  # Fallback for legacy
        "video_preset": video_preset or "cinematic",
        "visual_style": visual_style,
        "image_provider": image_provider,
        "total_images": total_images,
        "source_url": source_url,
        "instructions": instructions
    }
    
    # Start background thread
    thread = threading.Thread(
        target=_run_generation_async,
        args=(video_id, user_id, config_dict),
        daemon=True,
        name=f"video-gen-{video_id[:8]}"
    )
    
    # Track for timeout monitoring
    _active_jobs[video_id] = {
        "thread": thread,
        "started": datetime.utcnow()
    }
    
    thread.start()
    logger.info(f"Started background thread for video {video_id}")
    
    return video_id
