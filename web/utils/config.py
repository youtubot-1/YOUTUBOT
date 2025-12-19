"""
Configuration module for web GUI.
Loads environment variables for Supabase connection.
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Ensure project root is in path for bot imports
PROJECT_ROOT = Path(__file__).parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Load environment variables
load_dotenv()
load_dotenv(PROJECT_ROOT / "config" / "secrets.env")

# Supabase Configuration
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")

# Validation
if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise EnvironmentError(
        "Missing Supabase configuration. "
        "Please set SUPABASE_URL and SUPABASE_ANON_KEY in config/secrets.env"
    )

# App Configuration
VIDEO_GENERATION_TIMEOUT_MINUTES = 30
LONG_VIDEO_WARNING_MINUTES = 10
