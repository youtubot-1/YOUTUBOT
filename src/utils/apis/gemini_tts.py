"""
Google Gemini TTS Provider.

Uses Gemini 2.5 Flash TTS model via Cloud Text-to-Speech API.
Supports multilingual synthesis (en, es, etc.) with the same voice names.
"""
import os
import re
import asyncio
import subprocess
import tempfile
from pathlib import Path
from google.cloud import texttospeech

# Get project root
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SERVICE_ACCOUNT_FILE = PROJECT_ROOT / "config" / "service_account.json"

# Configuration
MAX_CHUNK_CHARS = 4000  # Gemini TTS supports longer text
MODEL_NAME = "gemini-2.5-flash-tts"


def chunk_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split text into chunks at sentence boundaries."""
    if len(text) <= max_chars:
        return [text]
    
    chunks = []
    current_chunk = ""
    
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    for sentence in sentences:
        if len(sentence) > max_chars:
            sub_parts = re.split(r'(?<=[,;])\s+', sentence)
            for part in sub_parts:
                if len(current_chunk) + len(part) + 1 <= max_chars:
                    current_chunk = f"{current_chunk} {part}".strip()
                else:
                    if current_chunk:
                        chunks.append(current_chunk)
                    current_chunk = part[:max_chars]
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
    """Concatenate multiple audio files using FFmpeg."""
    if len(audio_files) == 1:
        os.rename(audio_files[0], output_path)
        return output_path
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        for audio_file in audio_files:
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
        os.unlink(concat_list)
        for f in audio_files:
            try:
                os.unlink(f)
            except:
                pass


async def _generate_chunk(client, text: str, voice_name: str, language_code: str, 
                          output_path: str) -> str:
    """Generate audio for a single text chunk."""
    synthesis_input = texttospeech.SynthesisInput(text=text)
    
    voice_params = texttospeech.VoiceSelectionParams(
        language_code=language_code,
        name=voice_name,
        model_name=MODEL_NAME
    )
    
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3
    )
    
    response = await client.synthesize_speech(
        input=synthesis_input,
        voice=voice_params,
        audio_config=audio_config
    )
    
    with open(output_path, "wb") as f:
        f.write(response.audio_content)
    
    return output_path


async def call_gemini_tts_api(text: str, output_file: str, voice_name: str = "Puck", 
                              language_code: str = "en-US"):
    """
    Generate audio using Google Gemini TTS.
    
    Args:
        text: Text to convert to speech
        output_file: Path to save the audio file
        voice_name: Gemini voice name (e.g., "Puck", "Charon", "Kore")
        language_code: Language code (e.g., "en-US", "es-ES")
    
    Returns:
        Path to the generated audio file
    """
    # Setup credentials
    service_account_file = str(SERVICE_ACCOUNT_FILE)
    if os.path.exists(service_account_file):
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = service_account_file
    
    client = texttospeech.TextToSpeechAsyncClient()
    
    # Chunk text
    chunks = chunk_text(text)
    print(f"[TTS] Processing {len(chunks)} chunk(s) with Gemini voice '{voice_name}' ({language_code})")
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    if len(chunks) == 1:
        # Single chunk - direct generation
        await _generate_chunk(client, chunks[0], voice_name, language_code, output_file)
    else:
        # Multiple chunks - generate and concatenate
        temp_dir = Path(output_file).parent / ".tts_temp"
        temp_dir.mkdir(exist_ok=True)
        
        chunk_files = []
        for i, chunk in enumerate(chunks):
            chunk_file = str(temp_dir / f"chunk_{i:03d}.mp3")
            chunk_files.append(chunk_file)
            await _generate_chunk(client, chunk, voice_name, language_code, chunk_file)
        
        concatenate_audio_files(chunk_files, output_file)
        
        try:
            temp_dir.rmdir()
        except:
            pass
    
    print(f"[OK] Generated audio with Gemini voice '{voice_name}': {output_file}")
    return output_file


# All available Gemini voices
GEMINI_VOICES = [
    "Achernar", "Achird", "Algenib", "Algieba", "Alnilam", "Aoede", "Autonoe",
    "Callirrhoe", "Charon", "Despina", "Enceladus", "Erinome", "Fenrir", "Gacrux",
    "Iapetus", "Kore", "Laomedeia", "Leda", "Orus", "Puck", "Pulcherrima",
    "Rasalgethi", "Sadachbia", "Sadaltager", "Schedar", "Sulafat", "Umbriel",
    "Vindemiatrix", "Zephyr", "Zubenelgenubi"
]
