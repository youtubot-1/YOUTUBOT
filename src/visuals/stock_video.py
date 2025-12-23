import os
import json
import logging
import random
import os
import json
import logging
import random
from pathlib import Path
from src.utils.apis.pixabay_client import PixabayClient
import asyncio
import aiohttp
import shutil
from src.utils.apis.pixabay_video import download_video, download_video_async, extract_video_url_from_hit
from src.video.duration import get_video_duration

logger = logging.getLogger(__name__)

# Constants
DEFAULT_CLIP_PATH = Path("assets/videos/default_clip.mp4")
MIN_ACCEPTABLE_DURATION = 2.0 

class StockVerifyError(Exception):
    pass

def get_default_clip():
    """Return the path to the backup default clip."""
    if DEFAULT_CLIP_PATH.exists():
        return str(DEFAULT_CLIP_PATH.absolute())
    logger.warning(f"Default clip not found at {DEFAULT_CLIP_PATH}")
    return None

def verify_video_duration(video_path):
    """
    Verify video file is valid and return its duration.
    """
    try:
        duration = get_video_duration(video_path)
        if duration < MIN_ACCEPTABLE_DURATION:
            raise StockVerifyError(f"Video duration too short ({duration:.2f}s < {MIN_ACCEPTABLE_DURATION}s)")
        return duration
    except Exception as e:
        logger.error(f"Video verification failed for {video_path}: {e}")
        return 0

def select_clips_for_scene(search_results, required_duration, num_clips_target=None):
    """
    Select multiple clips to fill the required duration with visual variety.
    Args:
        search_results: List of Pixabay hit objects
        required_duration: Total seconds needed for this scene
        num_clips_target: Target number of clips (default: auto-calculate based on duration)
    Returns:
        List of selected hit objects (1-6 clips)
    """
    valid_hits = [h for h in search_results if 'videos' in h]
    
    if not valid_hits:
        return []
    
    # 1. Determine target number of clips
    if num_clips_target is None:
        num_clips_target = max(3, min(6, int(required_duration // 5)))
        
    # 2. Selection Strategy: FILTER-FIRST (Relevance + Bandwidth Cap)
    MAX_PREFERRED_DURATION = 15.0
    slice_duration = required_duration / num_clips_target
    
    preferred_hits = []
    backup_hits_long = [] # > 20s
    backup_hits_short = [] # < slice
    
    for h in valid_hits:
        dur = h.get('duration', 0)
        
        if slice_duration <= dur <= MAX_PREFERRED_DURATION:
            preferred_hits.append(h)
        elif dur > MAX_PREFERRED_DURATION:
            backup_hits_long.append(h)
        else:
            backup_hits_short.append(h)
            
    # Priority: Preferred -> Long Backup -> Short Backup
    candidates = preferred_hits + backup_hits_long + backup_hits_short
    selected = candidates[:num_clips_target] 
    
    return selected

def get_fallback_clips(client, original_query, required_duration, num_clips=3):
    """
    Try to find clips using BROAD CATEGORIES only.
    """
    generic_options = [
        "nature landscape", "abstract motion background", 
        "business technology", "city urban aerial", 
        "people lifestyle"
    ]
    for concept in generic_options:
        logger.info(f"Fallback search: '{concept}'")
        results = client.search_videos(concept)
        selected = select_clips_for_scene(results, required_duration, num_clips_target=num_clips)
        if selected: 
            return selected
    return None

async def download_scene_clips_concurrently(idx, files_to_download, raw_dir, session, semaphore):
    """
    Download clips for a single scene concurrently using asyncio.
    """
    download_tasks = []
    
    async def download_worker(src_type, source, out_path):
        async with semaphore:
            if src_type == 'default':
                try:
                    shutil.copy2(source, out_path)
                    return str(out_path)
                except Exception as e:
                    logger.error(f"Failed to copy default clip: {e}")
                    return None
            else:
                return await download_video_async(source, str(out_path), session)

    for j, (src_type, source) in enumerate(files_to_download):
         filename = f"scene_{idx:03d}_clip_{j+1:02d}.mp4"
         out_path = raw_dir / filename
         download_tasks.append(download_worker(src_type, source, out_path))
         
    results = await asyncio.gather(*download_tasks)
    
    # Filter valid and verify
    valid_paths = []
    for path in results:
        if path and verify_video_duration(path) > 0:
            valid_paths.append(path)
            
    return sorted(valid_paths) if valid_paths else []

async def search_and_download_clips_for_project(script_path, project_path):
    """
    Main entry point to get raw clips for a script (Async).
    """
    client = PixabayClient()
    
    with open(script_path, 'r', encoding='utf-8') as f:
        script_data = json.load(f)
        
    scenes = script_data.get('scenes', [])
    project_path = Path(project_path)
    raw_dir = project_path / "videos" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    scene_clips_map = {}
    
    # 5 concurrent downloads max globally
    semaphore = asyncio.Semaphore(5)
    
    async with aiohttp.ClientSession() as session:
        for i, scene in enumerate(scenes):
            idx = i + 1
            duration = scene.get('duration', 5)
            
            # Use 'search_terms' directly as strict instruction. 
            search_terms = scene.get('search_terms', '')
            if not search_terms:
                logger.warning(f"Scene {idx}: No search_terms found. Using narration fallback.")
                search_terms = scene.get('narration', '')[:30]
                
            # Clean query
            query = search_terms.replace(',', ' ')
            query = " ".join(query.split())[:100]
            
            logger.info(f"Scene {idx}: Searching for '{query}' ({duration}s)")
            
            # Calculate target clips
            target_clips_count = max(3, min(6, int(duration // 5)))
            
            # Search (Sync - blocking loop but unavoidable without async client refactor)
            results = client.search_videos(query)
            selected_hits = select_clips_for_scene(results, duration, num_clips_target=target_clips_count)
            
            # Fallback if ZERO hits
            if not selected_hits:
                logger.info(f"Scene {idx}: No clips found for '{query}'. Trying fallback.")
                fallback_hits = get_fallback_clips(client, query, duration, num_clips=target_clips_count)
                if fallback_hits:
                    selected_hits = fallback_hits
            
            # Prepare list
            files_to_download = []
            if not selected_hits:
                 logger.error(f"Scene {idx}: All searches failed. Using default clip.")
                 default = get_default_clip()
                 if default:
                     files_to_download = [('default', default)] * target_clips_count
            else:
                for hit in selected_hits:
                    url = extract_video_url_from_hit(hit)
                    if url:
                        files_to_download.append(('url', url))
                        
            # Download concurrently for this scene
            if files_to_download:
                downloaded_paths = await download_scene_clips_concurrently(idx, files_to_download, raw_dir, session, semaphore)
            else:
                downloaded_paths = []
    
            if downloaded_paths:
                scene_clips_map[idx] = downloaded_paths
                scene['video_clips'] = downloaded_paths
            else:
                logger.error(f"Scene {idx}: Failed to acquire any clips.")
                scene['video_clips'] = []

    # Save updated project file
    with open(script_path, 'w', encoding='utf-8') as f:
        json.dump(script_data, f, indent=4, ensure_ascii=False)
    
    print(f"✅ Updated project file with video paths: {script_path}")
    return scene_clips_map
