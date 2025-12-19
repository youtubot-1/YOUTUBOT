"""
Supabase client singleton for web GUI.
"""
import logging
from supabase import create_client, Client
from utils.config import SUPABASE_URL, SUPABASE_ANON_KEY

logger = logging.getLogger(__name__)

_client: Client = None


def get_supabase() -> Client:
    """
    Get or create Supabase client singleton.
    
    Returns:
        Supabase Client instance
    """
    global _client
    if _client is None:
        logger.info("Initializing Supabase client")
        _client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    return _client
