import os
import time
import logging
from pathlib import Path
from typing import List, Dict, Any
from src.upload.youtube import upload_video

logger = logging.getLogger(__name__)

def run_upload_workflow(
    video_path: str,
    title: str,
    description: str,
    tags: List[str]
) -> Dict[str, Any]:
    """
    Handle video upload with validation and retry logic.
    
    Args:
        video_path: Absolute path to the video file
        title: Video title
        description: Video description
        tags: List of tags
        
    Returns:
        Standardized result dictionary
    """
    # 1. Validation
    if not video_path:
        return {"success": False, "data": {}, "error": "No video path provided"}
        
    file_path = Path(video_path)
    if not file_path.exists():
        return {"success": False, "data": {}, "error": f"Video file not found: {video_path}"}
        
    if not file_path.is_file():
         return {"success": False, "data": {}, "error": f"Path is not a file: {video_path}"}
    
    # 2. Upload with retry
    retries = 3
    delay = 5 # seconds
    
    for attempt in range(retries):
        try:
            print(f"🚀 Uploading '{title}' (Attempt {attempt+1}/{retries})...")
            
            # Convert tags list to whatever format upload_video expects?
            # src/upload/youtube.py expects list based on `body = { 'tags': tags }` in API
            # standard youtube API expects list of strings.
            
            video_id = upload_video(
                file_path=str(file_path),
                title=title,
                description=description,
                tags=tags
            )
            
            if video_id:
                return {
                    "success": True,
                    "data": {"video_id": video_id, "url": f"https://youtu.be/{video_id}"},
                    "error": None
                }
            else:
                raise Exception("Upload function returned no Video ID")
                
        except Exception as e:
            logger.error(f"Upload failed (attempt {attempt+1}): {e}")
            if attempt < retries - 1:
                print(f"⚠️ Upload failed, retrying in {delay}s...")
                time.sleep(delay)
                delay *= 2 # Exponential backoff
            else:
                return {"success": False, "data": {}, "error": str(e)}
    
    return {"success": False, "data": {}, "error": "All upload attempts failed"}
