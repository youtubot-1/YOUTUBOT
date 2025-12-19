import os
import json
import time
import hashlib
import requests
import logging
from pathlib import Path
from datetime import datetime, timedelta

# API Configuration
PIXABAY_API_URL = "https://pixabay.com/api/videos/"
CACHE_DIR = Path("assets/cache/pixabay_responses")
CACHE_DURATION_HOURS = 24

# Setup logging
logger = logging.getLogger(__name__)

class PixabayClient:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("PIXABAY_API_KEY")
        if not self.api_key:
            logger.warning("Pixabay API key not found in environment variables.")
        
        # Ensure cache directory exists
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def _get_cache_path(self, query, params):
        """Generate a unique cache filename based on query and parameters."""
        # Create a deterministic string representation of the request
        param_str = json.dumps(params, sort_keys=True)
        unique_str = f"{query}_{param_str}"
        hash_digest = hashlib.md5(unique_str.encode()).hexdigest()
        return CACHE_DIR / f"{hash_digest}.json"

    def _is_cache_valid(self, cache_path):
        """Check if cache file exists and is within the validity period."""
        if not cache_path.exists():
            return False
        
        mtime = datetime.fromtimestamp(cache_path.stat().st_mtime)
        age = datetime.now() - mtime
        return age < timedelta(hours=CACHE_DURATION_HOURS)

    def _wait_for_rate_limit(self, response):
        """Respect X-RateLimit headers if present."""
        remaining = int(response.headers.get('X-RateLimit-Remaining', 100))
        reset_time = int(response.headers.get('X-RateLimit-Reset', 0))
        
        if remaining <= 1:
            wait_time = max(reset_time, 1)
            logger.warning(f"Pixabay rate limit reached. Waiting for {wait_time} seconds.")
            time.sleep(wait_time)

    def search_videos(self, query, per_page=20, min_width=1280, min_height=720, use_cache=True):
        """
        Search for videos on Pixabay.
        
        Args:
            query (str): Search term
            per_page (int): Number of results per page (3-200)
            min_width (int): Minimum video width
            min_height (int): Minimum video height
            use_cache (bool): Whether to use cached responses
            
        Returns:
            list: List of video objects or empty list if failed
        """
        params = {
            "key": self.api_key,
            "q": query,
            "video_type": "film",
            "per_page": per_page,
            "min_width": min_width,
            "min_height": min_height,
            "editors_choice": "false"
        }
        
        cache_path = self._get_cache_path(query, params)
        
        # 1. Try Cache
        if use_cache and self._is_cache_valid(cache_path):
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    logger.info(f"Using cached Pixabay results for query: '{query}'")
                    return json.load(f).get('hits', [])
            except Exception as e:
                logger.error(f"Error reading cache for '{query}': {e}")
        
        # 2. Make API Request
        if not self.api_key:
            logger.error("Cannot search Pixabay: No API key provided.")
            return []

        try:
            logger.info(f"Searching Pixabay for: '{query}'")
            response = requests.get(PIXABAY_API_URL, params=params, timeout=10)
            
            # Check for Rate Limit constraints before even checking status code
            # Note: Headers are usually returned even on error, but let's be safe
            if 'X-RateLimit-Remaining' in response.headers:
                 self._wait_for_rate_limit(response)

            if response.status_code == 200:
                data = response.json()
                
                # Cache the successful response
                try:
                    with open(cache_path, 'w', encoding='utf-8') as f:
                        json.dump(data, f, ensure_ascii=False)
                except Exception as e:
                    logger.warning(f"Failed to write cache for '{query}': {e}")
                
                return data.get('hits', [])
            
            elif response.status_code == 429:
                logger.warning("Pixabay API rate limit exceeded (429).")
                # Simple retry logic could go here, but we rely on header check above usually.
                # If we hit this, we should back off.
                return []
                
            else:
                logger.error(f"Pixabay API error {response.status_code}: {response.text}")
                return []
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Pixabay connection error for '{query}': {e}")
            return []
