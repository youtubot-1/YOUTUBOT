"""
Credits service for tracking user video generation credits.
Simple counter-based system: 1 credit per video, regardless of configuration.
"""
import logging
from services.supabase_client import get_supabase

logger = logging.getLogger(__name__)


def get_user_credits(user_id: str) -> int:
    """
    Get user's current credit balance.
    
    Args:
        user_id: UUID of the user
        
    Returns:
        Number of available credits (0 if not found)
    """
    try:
        supabase = get_supabase()
        result = supabase.table("profiles")\
            .select("credits")\
            .eq("id", user_id)\
            .single()\
            .execute()
        
        return result.data.get("credits", 0) if result.data else 0
    except Exception as e:
        logger.error(f"Failed to get credits for user {user_id}: {e}")
        return 0


def deduct_credit(user_id: str) -> bool:
    """
    Deduct 1 credit from user (called on successful video completion).
    
    Args:
        user_id: UUID of the user
        
    Returns:
        True if credit was deducted, False if insufficient credits
    """
    try:
        supabase = get_supabase()
        
        # Get current credits
        current = get_user_credits(user_id)
        
        if current <= 0:
            logger.warning(f"User {user_id} has no credits to deduct")
            return False
        
        # Update with new value
        supabase.table("profiles")\
            .update({"credits": current - 1})\
            .eq("id", user_id)\
            .execute()
        
        logger.info(f"Deducted 1 credit from user {user_id}. Remaining: {current - 1}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to deduct credit for user {user_id}: {e}")
        return False


def has_credits(user_id: str) -> bool:
    """
    Check if user has available credits.
    
    Args:
        user_id: UUID of the user
        
    Returns:
        True if user has at least 1 credit
    """
    return get_user_credits(user_id) > 0
