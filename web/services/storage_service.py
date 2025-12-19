"""
Storage service for uploading videos to Supabase Storage.
"""
import os
import logging
from datetime import datetime
from pathlib import Path

from services.supabase_client import get_supabase

logger = logging.getLogger(__name__)

BUCKET_NAME = "videos"


def upload_video_to_storage(local_path: str, user_id: str, video_id: str) -> str:
    """
    Upload video file to Supabase Storage.
    
    Args:
        local_path: Path to local video file
        user_id: User's UUID (used as folder name)
        video_id: Video's UUID (used in filename)
        
    Returns:
        Public URL of uploaded video
        
    Raises:
        Exception: If upload fails
    """
    supabase = get_supabase()
    
    # Validate file exists
    local_file = Path(local_path)
    if not local_file.exists():
        raise FileNotFoundError(f"Video file not found: {local_path}")
    
    # Generate unique filename with user folder
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"{user_id}/{video_id}_{timestamp}.mp4"
    
    logger.info(f"Uploading video to storage: {filename}")
    
    # Read file
    with open(local_path, "rb") as f:
        file_data = f.read()
    
    file_size_mb = len(file_data) / (1024 * 1024)
    logger.info(f"Video file size: {file_size_mb:.2f} MB")
    
    # Upload to storage
    try:
        result = supabase.storage.from_(BUCKET_NAME).upload(
            path=filename,
            file=file_data,
            file_options={"content-type": "video/mp4"}
        )
        logger.info(f"Upload successful: {filename}")
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise
    
    # Get public URL
    public_url = supabase.storage.from_(BUCKET_NAME).get_public_url(filename)
    logger.info(f"Public URL: {public_url}")
    
    # Delete local file after successful upload
    try:
        os.remove(local_path)
        logger.info(f"Deleted local file: {local_path}")
    except Exception as e:
        logger.warning(f"Failed to delete local file (continuing): {e}")
    
    return public_url
