import os
import requests
import logging
import aiohttp
from src.utils.apis.pixabay_client import PixabayClient

logger = logging.getLogger(__name__)

def download_video(video_url, output_path):
    """
    Download a video from a URL to a local path.
    Returns the path if successful, None otherwise.
    """
    if os.path.exists(output_path):
        return output_path
        
    try:
        logger.info(f"Downloading video: {video_url}")
        with requests.get(video_url, stream=True, timeout=30) as r:
            r.raise_for_status()
            with open(output_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        return output_path
    except Exception as e:
        logger.error(f"Failed to download video {video_url}: {e}")
        # Clean up partial download
        if os.path.exists(output_path):
            os.remove(output_path)
        return None

async def download_video_async(video_url, output_path, session):
    """
    Download a video asynchronously using existing aiohttp session.
    """
    if os.path.exists(output_path):
        return output_path
        
    try:
        logger.info(f"Downloading (Async): {video_url}")
        # Use a generous timeout for large video files
        timeout = aiohttp.ClientTimeout(total=300)
        async with session.get(video_url, timeout=timeout) as response:
            if response.status != 200:
                logger.error(f"Failed to download {video_url}, status: {response.status}")
                return None
                
            with open(output_path, 'wb') as f:
                while True:
                    chunk = await response.content.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
        return output_path
    except Exception as e:
        logger.error(f"Failed to download video {video_url} (async): {type(e).__name__}: {e}")
        if os.path.exists(output_path):
            os.remove(output_path)
        return None

def extract_video_url_from_hit(hit):
    """Extract the best available video URL from a Pixabay hit."""
    videos = hit.get('videos', {})
    # Preference order: large > medium > small > tiny
    for size in ['large', 'medium', 'small', 'tiny']:
        if size in videos and videos[size]['url']:
            return videos[size]['url']
    return None

def search_pixabay_videos(query, duration=None):
    """
    Search Pixabay for videos.
    Wrapper around PixabayClient to just return hits.
    """
    client = PixabayClient()
    return client.search_videos(query)
