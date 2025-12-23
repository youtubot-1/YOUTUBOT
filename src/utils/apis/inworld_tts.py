"""
Inworld AI TTS Provider - Default provider for YOUTUBOT.

Supports 12 languages, emotion markups, and cloned voices.
Automatically chunks long text and concatenates audio.
API Docs: https://docs.inworld.ai/api-reference/ttsAPI
"""
import os
import re
import base64
import asyncio
import subprocess
import tempfile
from pathlib import Path
import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type


# Configuration
MAX_CHUNK_CHARS = 1800  # Chunk size for API calls
DEFAULT_TEMPERATURE = 1.1
CLONED_VOICE_TEMPERATURE = 0.7


def chunk_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """
    Split text into chunks at sentence boundaries.
    
    Args:
        text: Full text to split
        max_chars: Maximum characters per chunk
        
    Returns:
        List of text chunks
    """
    if len(text) <= max_chars:
        return [text]
    
    chunks = []
    current_chunk = ""
    
    # Split on sentence boundaries (. ! ?)
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    for sentence in sentences:
        # If single sentence is too long, split on commas/semicolons
        if len(sentence) > max_chars:
            sub_parts = re.split(r'(?<=[,;])\s+', sentence)
            for part in sub_parts:
                if len(current_chunk) + len(part) + 1 <= max_chars:
                    current_chunk = f"{current_chunk} {part}".strip()
                else:
                    if current_chunk:
                        chunks.append(current_chunk)
                    current_chunk = part[:max_chars]  # Truncate if still too long
        elif len(current_chunk) + len(sentence) + 1 <= max_chars:
            current_chunk = f"{current_chunk} {sentence}".strip()
        else:
            if current_chunk:
                chunks.append(current_chunk)
            current_chunk = sentence
    
    if current_chunk:
        chunks.append(current_chunk)
    
    return chunks


def concatenate_audio_files(audio_files: list[str], output_path: str) -> str:
    """
    Concatenate multiple audio files using FFmpeg.
    
    Args:
        audio_files: List of audio file paths
        output_path: Path for concatenated output
        
    Returns:
        Path to concatenated audio file
    """
    if len(audio_files) == 1:
        # Just rename/move the single file
        os.rename(audio_files[0], output_path)
        return output_path
    
    # Create concat file list for FFmpeg
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        for audio_file in audio_files:
            # FFmpeg requires forward slashes and escaped single quotes
            escaped_path = audio_file.replace('\\', '/').replace("'", "'\\''")
            f.write(f"file '{escaped_path}'\n")
        concat_list = f.name
    
    try:
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", concat_list,
            "-c", "copy",
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        if result.returncode != 0:
            raise Exception(f"FFmpeg concat failed: {result.stderr[:200]}")
        
        return output_path
        
    finally:
        # Cleanup temp files
        os.unlink(concat_list)
        for f in audio_files:
            try:
                os.unlink(f)
            except:
                pass


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(Exception)
)
async def _generate_chunk(session: aiohttp.ClientSession, text: str, voice_id: str, 
                          model_id: str, temperature: float, headers: dict, 
                          output_path: str) -> str:
    """Generate audio for a single text chunk."""
    url = "https://api.inworld.ai/tts/v1/voice"
    
    payload = {
        "text": text,
        "voiceId": voice_id,
        "modelId": model_id,
        "temperature": temperature,
        "audioConfig": {
            "audioEncoding": "MP3"
        }
    }
    
    async with session.post(url, headers=headers, json=payload) as response:
        if response.status != 200:
            error_text = await response.text()
            raise Exception(f"Inworld API error {response.status}: {error_text}")
        
        response_json = await response.json()
        audio_base64 = response_json.get("audioContent")
        
        if not audio_base64:
            raise Exception("No audioContent in response")
        
        audio_bytes = base64.b64decode(audio_base64)
        
        with open(output_path, "wb") as f:
            f.write(audio_bytes)
        
        return output_path


async def call_inworld_api(text: str, output_file: str, voice_id: str = "Alex", 
                           model_id: str = "inworld-tts-1"):
    """
    Generate audio using Inworld AI TTS.
    Automatically chunks long text and concatenates results.
    
    Args:
        text: Text to convert to speech
        output_file: Path to save the audio file
        voice_id: Voice ID (e.g., "Alex", "Diego", or cloned voice ID)
        model_id: TTS model ("inworld-tts-1" or "inworld-tts-1-max")
    
    Returns:
        Path to the generated audio file
    """
    # Get credentials
    base64_credential = os.getenv("INWORLD_BASE64_CREDENTIAL")
    
    if not base64_credential:
        api_key = os.getenv("INWORLD_API_KEY")
        api_secret = os.getenv("INWORLD_API_SECRET")
        
        if not api_key or not api_secret:
            raise ValueError("INWORLD_BASE64_CREDENTIAL or INWORLD_API_KEY+INWORLD_API_SECRET not found")
        
        auth_string = f"{api_key}:{api_secret}"
        base64_credential = base64.b64encode(auth_string.encode()).decode()
    
    headers = {
        "Authorization": f"Basic {base64_credential}",
        "Content-Type": "application/json"
    }
    
    # Detect cloned voice and set temperature
    is_cloned = '__' in voice_id
    temperature = CLONED_VOICE_TEMPERATURE if is_cloned else DEFAULT_TEMPERATURE
    
    # Chunk text
    chunks = chunk_text(text)
    print(f"[TTS] Processing {len(chunks)} chunk(s) for voice '{voice_id}'")
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # Create temp directory for chunks
    temp_dir = Path(output_file).parent / ".tts_temp"
    temp_dir.mkdir(exist_ok=True)
    
    # Generate audio for all chunks asynchronously
    timeout = aiohttp.ClientTimeout(total=300)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        tasks = []
        chunk_files = []
        
        for i, chunk in enumerate(chunks):
            chunk_file = str(temp_dir / f"chunk_{i:03d}.mp3")
            chunk_files.append(chunk_file)
            
            task = _generate_chunk(
                session, chunk, voice_id, model_id, 
                temperature, headers, chunk_file
            )
            tasks.append(task)
        
        # Run all chunk generations in parallel
        await asyncio.gather(*tasks)
    
    # Concatenate all chunks
    concatenate_audio_files(chunk_files, output_file)
    
    # Cleanup temp directory
    try:
        temp_dir.rmdir()
    except:
        pass
    
    print(f"[OK] Generated audio with Inworld voice '{voice_id}': {output_file}")
    return output_file


# Voice constants for easy reference
INWORLD_ENGLISH_VOICES = [
    "Alex", "Ashley", "Blake", "Carter", "Clive", "Craig", "Deborah", 
    "Dennis", "Dominus", "Edward", "Hades", "Hana", "Luna", "Mark", 
    "Olivia", "Pixie", "Ronald", "Sarah", "Theodore", "Timothy", "Wendy"
]

INWORLD_SPANISH_VOICES = ["Diego", "Lupita", "Miguel", "Rafael"]

INWORLD_CLONED_VOICES = {
    "doctor_la_rosa": "default-gcdd69qhgz8soklttuqjiw__doctor"
}
