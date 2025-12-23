"""
Storage service for uploading videos to Supabase Storage.
"""
import os
import logging
import subprocess
from datetime import datetime
from pathlib import Path

from services.supabase_client import get_supabase

logger = logging.getLogger(__name__)

BUCKET_NAME = "videos"


def compress_video(input_path: str) -> str:
    """
    Compress video using FFmpeg with CRF 23 for optimal size/quality balance.
    
    Args:
        input_path: Path to original video
        
    Returns:
        Path to compressed video (or original if compression fails)
    """
    input_file = Path(input_path)
    output_path = input_file.parent / f"{input_file.stem}_compressed.mp4"
    
    original_size = input_file.stat().st_size / (1024 * 1024)
    logger.info(f"Compressing video: {original_size:.2f} MB")
    
    try:
        # FFmpeg compression: CRF 23 for good quality, medium preset for speed
        cmd = [
            "ffmpeg", "-y",
            "-i", str(input_path),
            "-c:v", "libx264",
            "-crf", "23",
            "-preset", "medium",
            "-c:a", "aac",
            "-b:a", "128k",
            "-movflags", "+faststart",  # Optimize for streaming
            str(output_path)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minute timeout
        )
        
        if result.returncode != 0:
            logger.warning(f"FFmpeg compression failed: {result.stderr[:200]}")
            return input_path  # Return original on failure
        
        compressed_size = output_path.stat().st_size / (1024 * 1024)
        savings = (1 - compressed_size / original_size) * 100
        logger.info(f"Compressed: {original_size:.2f} MB -> {compressed_size:.2f} MB ({savings:.1f}% reduction)")
        
        # Delete original, return compressed
        os.remove(input_path)
        return str(output_path)
        
    except subprocess.TimeoutExpired:
        logger.warning("Compression timed out, using original file")
        return input_path
    except FileNotFoundError:
        logger.warning("FFmpeg not found, skipping compression")
        return input_path
    except Exception as e:
        logger.warning(f"Compression error: {e}, using original file")
        return input_path


def upload_video_to_storage(local_path: str, user_id: str, video_id: str) -> str:
    """
    Compress and upload video file to Supabase Storage.
    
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
    
    # Compress video before upload
    compressed_path = compress_video(local_path)
    
    # Generate unique filename with user folder
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"{user_id}/{video_id}_{timestamp}.mp4"
    
    logger.info(f"Uploading video to storage: {filename}")
    
    # Read file
    with open(compressed_path, "rb") as f:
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
        os.remove(compressed_path)
        logger.info(f"Deleted local file: {compressed_path}")
    except Exception as e:
        logger.warning(f"Failed to delete local file (continuing): {e}")
    
    return public_url
