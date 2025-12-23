"""
Generate Voice Previews - Creates 5-second preview audio files for all voices.

Usage:
    python scripts/generate_previews.py --provider inworld
"""
import os
import sys
import json
import asyncio
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / "config" / "secrets.env")

VOICES_JSON = PROJECT_ROOT / "assets" / "voices" / "voices.json"
PREVIEWS_DIR = PROJECT_ROOT / "assets" / "voices" / "previews"

# Sample text for previews (5 seconds worth)
PREVIEW_TEXT_EN = "Hello! This is a sample of my voice. I hope you like how I sound."
PREVIEW_TEXT_ES = "Hola! Esta es una muestra de mi voz. Espero que te guste como sueno."


async def generate_preview(voice: dict, provider_filter: str = None) -> bool:
    """Generate a single voice preview."""
    voice_id = voice['voice_id']
    voice_name = voice['name']
    preview_file = voice.get('preview', f"{voice['id']}.mp3")
    language = voice['language']
    provider = voice['provider']
    
    # Skip if not matching provider filter
    if provider_filter and provider != provider_filter:
        print(f"  [SKIP] {voice_name} (provider: {provider})")
        return False
    
    output_path = PREVIEWS_DIR / preview_file
    
    # Skip if already exists
    if output_path.exists():
        print(f"  [OK] Already exists: {voice_name}")
        return True
    
    # Select text based on language
    text = PREVIEW_TEXT_ES if language == "es" else PREVIEW_TEXT_EN
    
    print(f"  [*] Generating: {voice_name} ({provider})...")
    
    try:
        if provider == "inworld":
            from src.utils.apis.inworld_tts import call_inworld_api
            await call_inworld_api(text, str(output_path), voice_id)
        elif provider == "elevenlabs":
            from src.utils.apis.ai33pro_tts import call_ai33pro_api
            await call_ai33pro_api(text, str(output_path), voice_id)
        elif provider == "gemini":
            from src.utils.apis.gemini_tts import call_gemini_tts_api
            language_code = "es-ES" if language == "es" else "en-US"
            await call_gemini_tts_api(text, str(output_path), voice_id, language_code)
        else:
            print(f"    [!] Unknown provider: {provider}")
            return False
        
        print(f"    [OK] Saved: {preview_file}")
        # Cooldown to avoid quota limits
        await asyncio.sleep(2)
        return True
        
    except Exception as e:
        error_msg = str(e)[:100]  # Truncate long errors
        print(f"    [FAIL] Error: {error_msg}")
        # Longer cooldown on error (might be quota)
        await asyncio.sleep(5)
        return False


async def main(provider_filter: str = None):
    """Generate previews for all voices."""
    print("=" * 50)
    print("Voice Preview Generator")
    print("=" * 50)
    
    # Load voices
    with open(VOICES_JSON, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    voices = data.get('voices', [])
    print(f"Found {len(voices)} voices in library")
    
    if provider_filter:
        print(f"Filtering by provider: {provider_filter}")
    
    # Ensure previews directory exists
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Generate previews
    success = 0
    skipped = 0
    failed = 0
    
    for voice in voices:
        try:
            result = await generate_preview(voice, provider_filter)
            if result is True:
                success += 1
            elif result is False:
                # Check if skipped due to filter or failed
                if provider_filter and voice['provider'] != provider_filter:
                    skipped += 1
                else:
                    failed += 1
        except Exception as e:
            print(f"    [FAIL] Unexpected error: {str(e)[:80]}")
            failed += 1
    
    print("")
    print("=" * 50)
    print(f"Results: [OK] {success} generated, [SKIP] {skipped} skipped, [FAIL] {failed} failed")
    print("=" * 50)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate voice preview audio files")
    parser.add_argument("--provider", choices=["inworld", "elevenlabs", "gemini"], 
                        help="Only generate for specific provider")
    
    args = parser.parse_args()
    
    asyncio.run(main(args.provider))
